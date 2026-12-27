# ESP-IDF project: runs the INT8 model on the ESP32-S3 and measures it (E37, Evaluationsprotokoll Abschnitt 4 und 5).
cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
project(benchmark)
