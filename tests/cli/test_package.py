from pathlib import Path
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]


def run(*arguments):
    return subprocess.run([str(value) for value in arguments], capture_output=True, text=True)


def require_pass(result):
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.fixture(scope="module")
def sdk_package(tmp_path_factory):
    area = tmp_path_factory.mktemp("package test with spaces")
    cmake = shutil.which("cmake")
    compiler = shutil.which("gcc")
    assert cmake and compiler, "CMake and native GCC are required"
    build, install = area / "sdk build", area / "sdk install"
    require_pass(run(cmake, "-S", ROOT, "-B", build, "-G", "Ninja", "-DBUILD_TESTING=OFF",
                     "-DCMAKE_C_COMPILER=" + compiler, "-DRTOSTWIN_PROFILE=trace", "-DRTOSTWIN_RECORD_CAPACITY=32"))
    require_pass(run(cmake, "--build", build))
    require_pass(run(cmake, "--install", build, "--prefix", install))
    return cmake, area, install


def configure_consumer(package, name, *settings):
    cmake, area, install = package
    build = area / name
    require_pass(run(cmake, "-S", ROOT / "tests/integration/package_consumer", "-B", build,
                     "-G", "Ninja", "-DCMAKE_PREFIX_PATH=" + str(install), *settings))
    return cmake, build


def test_installed_sdk_runs_with_matching_config_and_space_paths(sdk_package):
    cmake, build = configure_consumer(sdk_package, "application build", "-DCONSUMER_EXPECTED_CAPACITY=32")
    require_pass(run(cmake, "--build", build))
    executable = next(path for path in (build / "consumer", build / "consumer.exe") if path.is_file())
    require_pass(run(executable))


@pytest.mark.parametrize("setting,diagnostic", [
    ("-DCONSUMER_CAPACITY_OVERRIDE=16", "Record capacity conflicts with the compiled SDK archive"),
    ("-DCONSUMER_BAD_FINGERPRINT=ON", "Generated configuration fingerprint conflicts"),
])
def test_installed_sdk_rejects_mismatched_generated_config(sdk_package, setting, diagnostic):
    cmake, build = configure_consumer(sdk_package, "bad " + diagnostic[:8], setting)
    result = run(cmake, "--build", build)
    assert result.returncode != 0
    assert diagnostic in result.stdout + result.stderr


def test_matching_generated_fingerprint_compiles(tmp_path):
    compiler = shutil.which("gcc")
    assert compiler
    source = tmp_path / "fingerprint.c"
    source.write_text('#include <rtostwin/rtostwin.h>\n', encoding="utf-8")
    fingerprint = (0x52540101 ^ (16 * 0x9E3779B1) ^ (128 * 0x85EBCA6B) ^ 1) & 0xFFFFFFFF
    result = run(compiler, "-std=c99", "-I", ROOT / "sdk/include",
                 "-DRTOSTWIN_EXPECTED_CONFIG_FINGERPRINT=" + str(fingerprint),
                 "-c", source, "-o", tmp_path / "probe.o")
    require_pass(result)


def test_public_status_layout_is_fixed_with_short_enums(tmp_path):
    compiler = shutil.which("gcc")
    assert compiler
    source = tmp_path / "status.c"
    source.write_text('#include <rtostwin/types.h>\n'
                      'typedef char status_width[(sizeof(rtostwin_status_t)==4)?1:-1];\n'
                      'typedef char poll_width[(sizeof(rtostwin_poll_result_t)==8)?1:-1];\n', encoding="utf-8")
    require_pass(run(compiler, "-std=c99", "-fshort-enums", "-I", ROOT / "sdk/include",
                     "-c", source, "-o", tmp_path / "status.o"))


def test_installed_archive_has_no_wall_clock_member_timestamps(sdk_package):
    _, _, install = sdk_package
    archive = (install / "lib/librtostwin.a").read_bytes()
    assert archive.startswith(b"!<arch>\n")
    position = 8
    members = 0
    while position < len(archive):
        header = archive[position:position + 60]
        assert len(header) == 60 and header[58:60] == b"`\n"
        assert int(header[16:28].strip() or b"0") == 0, "Archive embeds wall-clock build time"
        size = int(header[48:58])
        position += 60 + size + (size % 2)
        members += 1
    assert position == len(archive) and members >= 5


def test_source_sdk_runs_through_the_same_target(sdk_package):
    cmake, build = configure_consumer(sdk_package, "source build", "-DRTOSTWIN_SOURCE_DIR=" + str(ROOT),
                                      "-DRTOSTWIN_PROFILE=trace", "-DRTOSTWIN_RECORD_CAPACITY=32", "-DCONSUMER_EXPECTED_CAPACITY=32")
    require_pass(run(cmake, "--build", build))
    executable = next(path for path in (build / "consumer", build / "consumer.exe") if path.is_file())
    require_pass(run(executable))


def test_modern_and_legacy_lifecycle_targets_cannot_mix(sdk_package):
    cmake, area, _ = sdk_package
    result = run(cmake, "-S", ROOT / "tests/integration/package_consumer", "-B", area / "mixed ABIs",
                 "-G", "Ninja", "-DRTOSTWIN_SOURCE_DIR=" + str(ROOT), "-DCONSUMER_LINK_LEGACY=ON",
                 "-DRTOSTWIN_BUILD_LEGACY_COMPAT=ON",
                 "-DRTOSTWIN_V1_CONFIG_DIR=" + str(ROOT / "sdk/compat/v1/config/default"),
                 "-DRTOSTWIN_V1_INCLUDE_DIRS=" + str(ROOT / "tests/legacy_c/mocks"))
    assert result.returncode != 0
    assert "RTOSTWIN_API" in result.stdout + result.stderr


@pytest.mark.parametrize('macro,value,diagnostic', [('RTOSTWIN_PROFILE','0','Profile conflicts'),('RTOSTWIN_OBJECT_CAPACITY','2','Object capacity conflicts')])
def test_installed_header_rejects_conflicting_selector(sdk_package,tmp_path,macro,value,diagnostic):
    _,_,install=sdk_package
    source=tmp_path/'probe.c'; source.write_text('#include <rtostwin/config.h>\n')
    result=run(shutil.which('gcc'),'-I'+str(install/'include'),'-DRTOSTWIN_USE_BUILD_CONFIG=1',f'-D{macro}={value}','-c',source,'-o',tmp_path/'probe.o')
    assert result.returncode != 0 and diagnostic in result.stderr

@pytest.mark.parametrize('definitions', [('-DRTOSTWIN_PROFILE=0','-DRTOSTWIN_RECORD_CAPACITY=16','-DRTOSTWIN_COMPILED_CATEGORIES=1'),('-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_RECORD_CAPACITY=32','-DRTOSTWIN_COMPILED_CATEGORIES=15','-DRTOSTWIN_OBJECT_CAPACITY=2')])
def test_wrong_header_archive_fingerprint_fails_at_init(sdk_package,tmp_path,definitions):
    _,_,install=sdk_package
    source=tmp_path/'consumer.c'
    source.write_text('''#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
uint32_t rtostwin_port_lock(void){return 0;}
void rtostwin_port_unlock(uint32_t x){(void)x;}
uint64_t rtostwin_port_time_now(void){return 0;}
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *p,size_t n){(void)p;(void)n;return RTOSTWIN_STATUS_UNSUPPORTED;}
int main(void){const rtostwin_config_t c=RTOSTWIN_CONFIG_INIT;return rtostwin_init(&c)==RTOSTWIN_STATUS_CONFIG_MISMATCH ? 0 : 1;}
''')
    exe=tmp_path/'consumer.exe'
    require_pass(run(shutil.which('gcc'),'-std=c99','-I'+str(ROOT/'sdk/include'),*definitions,source,install/'lib/librtostwin.a','-o',exe))
    require_pass(run(exe))

def test_profile_alone_changes_archive_fingerprint(tmp_path):
    build=tmp_path/'disabled'
    require_pass(run('cmake','-S',ROOT,'-B',build,'-G','Ninja','-DBUILD_TESTING=OFF','-DRTOSTWIN_PROFILE=disabled'))
    require_pass(run('cmake','--build',build))
    source=tmp_path/'consumer.c'
    source.write_text('''#include <rtostwin/rtostwin.h>
int main(void) { const rtostwin_config_t c=RTOSTWIN_CONFIG_INIT; return rtostwin_init(&c)==RTOSTWIN_STATUS_CONFIG_MISMATCH ? 0 : 1; }
''')
    exe=tmp_path/'consumer.exe'
    require_pass(run(shutil.which('gcc'),'-I'+str(ROOT/'sdk/include'),'-DRTOSTWIN_PROFILE=2','-DRTOSTWIN_COMPILED_CATEGORIES=0',source,build/'sdk/librtostwin.a','-o',exe))
    require_pass(run(exe))
