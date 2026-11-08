cmake_minimum_required(VERSION 3.24)
project(RTOSTwinBaseline VERSION 0.1.0 LANGUAGES C)

# P0 builds the existing native tests. This is not a portable firmware SDK build.
set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)
enable_testing()
include(cmake/LegacyTests.cmake)
