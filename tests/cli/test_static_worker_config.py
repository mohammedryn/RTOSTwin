import pytest
import shutil
import json
import hashlib
import subprocess
from pathlib import Path
from dataclasses import replace
from rtostwin_cli.config import ProjectConfig, validate_config

def test_worker_feature_changes_identity_and_requires_trace_freertos():
    base = ProjectConfig(path=Path('.'), name='x', source=Path('.'), cpu='cortex-m4', profile='trace', compiled_categories=15)
    enabled = replace(base, static_worker=1)
    assert enabled.config_fingerprint != base.config_fingerprint
    assert enabled.normalized()['sdk']['static_worker'] == 1
    assert not validate_config(enabled).ok
    enabled = replace(enabled, rtos_kind='freertos', rtos_version='11.1.0', kernel_path=Path('.'), port_dir=Path('.'), config_dir=Path('.'))
    assert validate_config(enabled).ok
    assert not validate_config(replace(enabled, profile='minimal', compiled_categories=1)).ok

def test_normalized_worker_metadata_cannot_be_explicit_zero():
    from rtostwin_cli.manifest import _configuration, ManifestError
    c = ProjectConfig(path=Path('.'), name='x', source=Path('.'), cpu='cortex-m4')
    normalized = c.normalized()
    normalized['sdk']['static_worker'] = 0
    import pytest
    with pytest.raises(ManifestError):
        _configuration({'configuration': normalized, 'abi_version': 1, 'config_fingerprint': c.config_fingerprint})

@pytest.fixture(scope='module')
def enabled_package(tmp_path_factory):
    import os
    from rtostwin_cli.build import build_sdk
    root=Path(__file__).resolve().parents[2]
    if not os.environ.get('FREERTOS_KERNEL_PATH') or not os.environ.get('ARM_NONE_EABI_GCC'):
        pytest.skip('pinned kernel and Arm compiler unavailable')
    kernel=Path(os.environ['FREERTOS_KERNEL_PATH']); cc=Path(os.environ['ARM_NONE_EABI_GCC'])
    tmp_path=tmp_path_factory.mktemp('worker-package'); config_dir=tmp_path/'config'; config_dir.mkdir()
    config_text=(root/'examples/common/freertos/FreeRTOSConfig.h').read_text().replace('#ifndef RTOSTWIN_EXAMPLE_CPU_HZ', '#define RTOSTWIN_EXAMPLE_CPU_HZ 84000000\n#define RTOSTWIN_EXAMPLE_PRIO_BITS 4\n#ifndef RTOSTWIN_EXAMPLE_CPU_HZ')
    (config_dir/'FreeRTOSConfig.h').write_text(config_text)
    c=ProjectConfig(path=tmp_path/'p.toml',name='worker',source=root,cpu='cortex-m4',float_abi='hard',fpu='fpv4-sp-d16',toolchain_bin=cc.parent,
        profile='trace',compiled_categories=15,static_worker=1,rtos_kind='freertos',rtos_version='11.1.0',kernel_path=kernel,
        port_dir=kernel/'portable/GCC/ARM_CM4F',config_dir=config_dir)
    result=build_sdk(c,tmp_path/'package')
    return tmp_path/'package', c, cc, result


def test_actual_enabled_package_and_installed_consumer(enabled_package, tmp_path):
    from rtostwin_cli.manifest import inspect_artifact
    package,c,cc,result=enabled_package
    assert inspect_artifact(package).data['identity']['config_fingerprint']==c.config_fingerprint
    assert result.data['identity']['configuration']['sdk']['static_worker']==1
    resources=json.loads((package/'resource-report.json').read_text())
    assert resources['worker']['caller_task_and_stack']=='caller-supplied; size depends on kernel configuration'
    source=tmp_path/'consumer.c'; source.write_text('#include <rtostwin/config.h>\nint f(void){return 0;}\n')
    base=[str(cc),'-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16',
          '-I'+str(package/'install/include'),'-DRTOSTWIN_USE_BUILD_CONFIG=1','-c',str(source),'-o',str(tmp_path/'test.o')]
    assert subprocess.run(base,capture_output=True).returncode==0
    conflict=subprocess.run(base+['-DRTOSTWIN_STATIC_WORKER=0'],capture_output=True,text=True)
    assert conflict.returncode!=0 and 'Static worker conflicts' in conflict.stderr
    wrong=replace(c,static_worker=0).config_fingerprint
    conflict=subprocess.run(base+[f'-DRTOSTWIN_EXPECTED_CONFIG_FINGERPRINT={wrong}'],capture_output=True,text=True)
    assert conflict.returncode!=0 and 'fingerprint conflicts' in conflict.stderr


@pytest.mark.parametrize('mutation', ['missing_worker_header','missing_adapter_header','missing_error','misplaced_error','wrapped_guard','inert_fingerprint','missing_guard'])
def test_rehashed_enabled_package_rejects_incomplete_contract(enabled_package,tmp_path,mutation):
    from rtostwin_cli.manifest import ManifestError, inspect_artifact
    from rtostwin_cli.config import canonical_bytes
    package=tmp_path/'package'; shutil.copytree(enabled_package[0],package)
    manifest=package/'manifest.json'; data=json.loads(manifest.read_text())
    if mutation.startswith('missing_') and mutation.endswith('_header'):
        name='install/include/rtostwin_freertos_worker.h' if mutation=='missing_worker_header' else 'install/include/rtostwin_freertos.h'
        (package/name).unlink(); del data['files'][name]
    else:
        name='install/include/rtostwin/config.h' if mutation=='inert_fingerprint' else 'install/include/rtostwin/build_config.h'
        header=package/name; text=header.read_text()
        if mutation=='missing_error': text=text.replace('#error "Static worker conflicts with the compiled SDK archive"', '/* no error */')
        elif mutation=='misplaced_error':
            error='#error "Static worker conflicts with the compiled SDK archive"'
            text=text.replace(error, '/* moved */').replace('#ifndef RTOSTWIN_STATIC_WORKER', '#if 0\n'+error+'\n#endif\n#ifndef RTOSTWIN_STATIC_WORKER', 1)
        elif mutation=='wrapped_guard':
            marker='#if defined(RTOSTWIN_STATIC_WORKER) && RTOSTWIN_STATIC_WORKER != 1'
            text=text.replace(marker, '#if 0\n'+marker, 1).replace('#ifndef RTOSTWIN_STATIC_WORKER', '#endif\n#ifndef RTOSTWIN_STATIC_WORKER', 1)
        elif mutation=='missing_guard': text=text.replace('#if defined(RTOSTWIN_STATIC_WORKER) && RTOSTWIN_STATIC_WORKER != 1', '#if 0')
        else:
            term='(RTOSTWIN_STATIC_WORKER * UINT32_C(0x165667b1))'
            text=text.replace(term, '0u') + '\n/* '+term+' */\n'
        header.write_text(text)
        data['files'][name]=hashlib.sha256(header.read_bytes()).hexdigest()
    data['sdk_artifact_id']=hashlib.sha256(canonical_bytes({'identity':data['identity'],'files':data['files']})).hexdigest()
    manifest.write_text(json.dumps(data))
    with pytest.raises(ManifestError): inspect_artifact(package)


def test_worker_symbol_text_without_defined_function_is_not_implementation(tmp_path):
    from rtostwin_cli.manifest import _archive_defines_worker
    from test_manifest import elf_object, write_archive
    path=tmp_path/'fake.a'
    write_archive(path, elf_object()+b'rtostwin_freertos_worker_start\x00')
    assert not _archive_defines_worker(path)


@pytest.mark.parametrize('profile', ['health', 'flight'])
def test_health_worker_package_and_arm_consumer(tmp_path, profile):
    import os
    from rtostwin_cli.build import build_sdk
    from rtostwin_cli.manifest import inspect_artifact
    if not os.environ.get('FREERTOS_KERNEL_PATH') or not os.environ.get('ARM_NONE_EABI_GCC'):
        pytest.skip('pinned kernel and Arm compiler unavailable')
    root=Path(__file__).resolve().parents[2]; kernel=Path(os.environ['FREERTOS_KERNEL_PATH']); cc=Path(os.environ['ARM_NONE_EABI_GCC'])
    config_dir=tmp_path/'config'; config_dir.mkdir()
    text=(root/'examples/common/freertos/FreeRTOSConfig.h').read_text().replace('#ifndef RTOSTWIN_EXAMPLE_CPU_HZ', '#define RTOSTWIN_EXAMPLE_CPU_HZ 84000000\n#define RTOSTWIN_EXAMPLE_PRIO_BITS 4\n#ifndef RTOSTWIN_EXAMPLE_CPU_HZ')
    (config_dir/'FreeRTOSConfig.h').write_text(text)
    c=ProjectConfig(path=tmp_path/'p.toml',name='health',source=root,cpu='cortex-m4',float_abi='hard',fpu='fpv4-sp-d16',toolchain_bin=cc.parent,
        profile=profile,compiled_categories=16,static_worker=1,rtos_kind='freertos',rtos_version='11.1.0',kernel_path=kernel,
        port_dir=kernel/'portable/GCC/ARM_CM4F',config_dir=config_dir)
    package=tmp_path/'package'; build_sdk(c,package); assert inspect_artifact(package).data['identity']['config_fingerprint']==c.config_fingerprint
    source=tmp_path/'consumer.c'; source.write_text(r"""
#include <rtostwin/rtostwin.h>
#include <rtostwin/port.h>
#include <rtostwin/health.h>
#include <rtostwin_freertos_health.h>
void *memset(void *p,int v,size_t n){unsigned char *q=p;while(n--)*q++=(unsigned char)v;return p;}
void *memcpy(void *d,const void *s,size_t n){unsigned char *a=d;const unsigned char *b=s;while(n--)*a++=*b++;return d;}
void *memmove(void *d,const void *s,size_t n){return memcpy(d,s,n);}
int memcmp(const void *a,const void *b,size_t n){const unsigned char *x=a,*y=b;while(n--){if(*x!=*y)return *x-*y;++x;++y;}return 0;}
uint32_t rtostwin_port_lock(void){return 0;}
void rtostwin_port_unlock(uint32_t s){(void)s;}
uint64_t rtostwin_port_time_now(void){return 0;}
rtostwin_status_t rtostwin_port_tx_start(const uint8_t *p,size_t n){(void)p;(void)n;return RTOSTWIN_STATUS_NOT_READY;}
UBaseType_t uxTaskGetTaskNumber(TaskHandle_t h){(void)h;return 0;}
int main(void){rtostwin_config_t c=RTOSTWIN_CONFIG_INIT;rtostwin_health_config_t h=RTOSTWIN_HEALTH_CONFIG_INIT;
 h.source=rtostwin_freertos_health_source();return (int)(rtostwin_init(&c)+rtostwin_health_configure(&h));}
""")
    command=[str(cc),'-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16','-DRTOSTWIN_USE_BUILD_CONFIG=1',
             '-I'+str(package/'install/include'),'-I'+str(config_dir),'-I'+str(kernel/'include'),'-I'+str(kernel/'portable/GCC/ARM_CM4F'),'-c',str(source),'-o',str(tmp_path/'consumer.o')]
    result=subprocess.run(command,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    linked=tmp_path/'consumer.elf'
    link=[str(cc),'-mcpu=cortex-m4','-mthumb','-mfloat-abi=hard','-mfpu=fpv4-sp-d16','-nostdlib','-Wl,-e,main',
          str(tmp_path/'consumer.o'),str(package/'install/lib/librtostwin_freertos.a'),str(package/'install/lib/librtostwin.a'),'-lgcc','-o',str(linked)]
    result=subprocess.run(link,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    from rtostwin_cli.config import canonical_bytes
    from rtostwin_cli.manifest import ManifestError
    for mutation in ('health_header', 'inactive_guard', 'missing_health_archive'):
        altered=tmp_path/mutation; shutil.copytree(package,altered)
        manifest=altered/'manifest.json'; data=json.loads(manifest.read_text())
        if mutation == 'health_header':
            name='install/include/rtostwin/health.h'; target=altered/name
            target.write_text(target.read_text()+'\n/* tampered */\n')
        elif mutation == 'inactive_guard':
            name='install/include/rtostwin/build_config.h'; target=altered/name
            target.write_text(target.read_text().replace('#if defined(RTOSTWIN_PROFILE)', '#if 0\n#if defined(RTOSTWIN_PROFILE)', 1).replace('#ifndef RTOSTWIN_PROFILE', '#endif\n#ifndef RTOSTWIN_PROFILE', 1))
        else:
            name='install/lib/librtostwin.a'; target=altered/name
            ar=cc.with_name(cc.name.replace('gcc','ar'))
            result=subprocess.run([str(ar),'d',str(target),'health.c.obj'],capture_output=True,text=True)
            assert result.returncode==0,result.stderr
        data['files'][name]=hashlib.sha256(target.read_bytes()).hexdigest()
        data['sdk_artifact_id']=hashlib.sha256(canonical_bytes({'identity':data['identity'],'files':data['files']})).hexdigest()
        manifest.write_text(json.dumps(data))
        with pytest.raises(ManifestError): inspect_artifact(altered)
