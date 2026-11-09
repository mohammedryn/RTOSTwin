import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def test_disabled_archive_links_without_port_and_elides_event_arguments(tmp_path):
    (tmp_path / 'CMakeLists.txt').write_text(f'''cmake_minimum_required(VERSION 3.20)
project(disabled C)
add_subdirectory("{(ROOT / 'sdk').as_posix()}" sdk)
add_executable(consumer consumer.c)
target_link_libraries(consumer PRIVATE RTOSTwin::rtostwin)
''')
    (tmp_path / 'consumer.c').write_text('''#include <assert.h>
#include <rtostwin/rtostwin.h>
#include <rtostwin/events.h>
int main(void) {
  int value=0; rtostwin_config_t cfg=RTOSTWIN_CONFIG_INIT;
  RTOSTWIN_EVENT(++value,++value,++value); assert(value==0);
  assert(rtostwin_init(&cfg)==RTOSTWIN_STATUS_OK);
  assert(rtostwin_record((uint16_t)++value,0,0)==RTOSTWIN_STATUS_UNSUPPORTED && value==1);
  assert(rtostwin_init(NULL)==RTOSTWIN_STATUS_INVALID);
  cfg.config_fingerprint ^= 1u; assert(rtostwin_init(&cfg)==RTOSTWIN_STATUS_CONFIG_MISMATCH);
  assert(rtostwin_start()==RTOSTWIN_STATUS_OK);
  assert(rtostwin_stop()==RTOSTWIN_STATUS_OK);
  assert(rtostwin_poll(1).status==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_isr_enter(1)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_isr_exit(1)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_record_isr(0x8000,0,0)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_set_session_id(1)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_set_build_identity(0,0)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_set_object_map_provider(0,0)==RTOSTWIN_STATUS_UNSUPPORTED);
  assert(rtostwin_clock_discontinuity(1,1)==RTOSTWIN_STATUS_UNSUPPORTED);
  { rtostwin_clock_info_t info; rtostwin_stats_t stats; rtostwin_clock32_t clock; uint64_t out;
    assert(rtostwin_get_clock_info(&info)==RTOSTWIN_STATUS_UNSUPPORTED);
    rtostwin_get_stats(&stats); assert(stats.records_written==0);
    assert(rtostwin_clock32_reset(&clock,100)==RTOSTWIN_STATUS_OK);
    assert(rtostwin_clock32_sample(&clock,2,1,&out)==RTOSTWIN_STATUS_OK && out==2);
  }
  rtostwin_tx_complete(1);
  return 0;
}''')
    build=tmp_path/'build'
    subprocess.run(['cmake','-S',str(tmp_path),'-B',str(build),'-G','Ninja','-DRTOSTWIN_PROFILE=disabled'],check=True,capture_output=True,text=True)
    subprocess.run(['cmake','--build',str(build)],check=True,capture_output=True,text=True)
    exe=build / ('consumer.exe' if __import__('os').name=='nt' else 'consumer')
    subprocess.run([str(exe)],check=True)
import pytest

@pytest.mark.parametrize('options', [
    ['-DRTOSTWIN_RECORD_CAPACITY=17'], ['-DRTOSTWIN_FRAME_BYTES=129'],
    ['-DRTOSTWIN_COMPILED_CATEGORIES=2'], ['-DRTOSTWIN_PROFILE=trace','-DRTOSTWIN_COMPILED_CATEGORIES=32'],
    ['-DRTOSTWIN_PROFILE=health','-DRTOSTWIN_COMPILED_CATEGORIES=32'], ['-DRTOSTWIN_PROFILE=unknown'],
    ['-DRTOSTWIN_PROFILE=disabled','-DRTOSTWIN_BUILD_FREERTOS_ADAPTER=ON'],
])
def test_rejects_unavailable_or_incompatible_bundles(tmp_path, options):
    result=subprocess.run(['cmake','-S',str(ROOT),'-B',str(tmp_path/'build'),'-G','Ninja',*options],capture_output=True,text=True)
    assert result.returncode != 0, result.stdout

def test_direct_headers_reject_nonminimal_without_trace(tmp_path):
    source=tmp_path/'check.c'; source.write_text('#include <rtostwin/config.h>\nint main(void){return 0;}\n')
    args=['gcc','-std=c99','-I'+str(ROOT/'sdk/include'),'-DRTOSTWIN_COMPILED_CATEGORIES=2','-c',str(source),'-o',str(tmp_path/'check.o')]
    assert subprocess.run(args,capture_output=True).returncode != 0
    assert subprocess.run(args+['-DRTOSTWIN_PROFILE=2'],capture_output=True).returncode == 0
