cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(hrv_bench)

set(HRV_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/../..)

target_sources(app PRIVATE
  src/main.c
  ${HRV_ROOT}/src/hrv_td.c
  ${HRV_ROOT}/src/hrv_sdann.c
  ${HRV_ROOT}/src/hrv_ringbuf.c
  ${HRV_ROOT}/src/hrv_lomb.c
  ${HRV_ROOT}/src/hrv_fd.c
)
target_include_directories(app PRIVATE ${HRV_ROOT}/include)
