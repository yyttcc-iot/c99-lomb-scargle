cmake_minimum_required(VERSION 3.16)
project(hrv_lib C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

if(NOT CMAKE_BUILD_TYPE)
  set(CMAKE_BUILD_TYPE Release)
endif()

add_library(hrv
  src/hrv_td.c
  src/hrv_sdann.c
  src/hrv_ringbuf.c
  src/hrv_lomb.c
  src/hrv_fd.c
)
target_include_directories(hrv PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
target_compile_options(hrv PRIVATE -Wall -Wextra -Wconversion)

if(NOT CMAKE_CROSSCOMPILING)
  enable_testing()

  add_executable(hrv_ref test/hrv_ref.c)
  target_link_libraries(hrv_ref hrv m)

  # table-trig build (recommended MCU configuration) for the accuracy
  # ablation: library recompiled with HRV_LOMB_TRIG_TABLE=1
  add_library(hrv_fast
    src/hrv_td.c src/hrv_sdann.c src/hrv_ringbuf.c src/hrv_lomb.c
    src/hrv_fd.c)
  target_include_directories(hrv_fast PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)
  target_compile_definitions(hrv_fast PUBLIC HRV_LOMB_TRIG_TABLE=1)
  target_compile_options(hrv_fast PRIVATE -Wall -Wextra -Wconversion)

  add_executable(hrv_ref_fast test/hrv_ref.c)
  target_link_libraries(hrv_ref_fast hrv_fast m)

  add_executable(test_lomb_table test/test_lomb.c)
  target_link_libraries(test_lomb_table hrv_fast m)
  add_test(NAME test_lomb_table COMMAND test_lomb_table)

  add_executable(hrv_bench_desktop benchmark/bench_desktop.c)
  target_link_libraries(hrv_bench_desktop hrv m)

  foreach(t test_td test_sdann test_lomb test_ringbuf)
    add_executable(${t} test/${t}.c)
    target_link_libraries(${t} hrv m)
    target_compile_options(${t} PRIVATE -Wall -Wextra)
    add_test(NAME ${t} COMMAND ${t})
  endforeach()
endif()
