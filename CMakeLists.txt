cmake_minimum_required(VERSION 3.14)
project(FuzzumEngine
    VERSION 1.0.0
    DESCRIPTION "3D Crossplatform GameEngine"
    LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

function(DeclareModule TYPE SRCS INCS)
    get_filename_component(NAME "${CMAKE_CURRENT_SOURCE_DIR}" NAME)

    if(TYPE STREQUAL "LIB")
        add_library(${NAME} STATIC ${SRCS})
        target_include_directories(${NAME} PUBLIC ${INCS})

    elseif(TYPE STREQUAL "DLL")
        add_library(${NAME} SHARED ${SRCS})
        target_include_directories(${NAME} PUBLIC ${INCS})

    elseif(TYPE STREQUAL "EXE")
        if(ANDROID)
            add_library(${NAME} SHARED ${SRCS})
            target_link_options(${NAME} PRIVATE "-u" "ANativeActivity_onCreate")
        else()
            add_executable(${NAME} ${SRCS})
        endif()
        target_include_directories(${NAME} PRIVATE ${INCS})
    endif()

    if(ANDROID)
        target_link_libraries(${NAME} PUBLIC native_app_glue android log)
    endif()
endfunction()


add_subdirectory(Engine/Source)
