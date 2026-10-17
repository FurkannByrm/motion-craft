cmake_minimum_required(VERSION 3.10)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)



include_directories(include)
add_executable(trajectory src/trajectory/trajectory_generation.cpp
                                        polynomial.cpp
                                        trapezoidal.cpp
                                        s_curve.cpp
                                        main.cpp)



