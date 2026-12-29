cmake_minimum_required(VERSION 3.14)
project(FuzzumEngine
    VERSION 1.0.0
    DESCRIPTION "3D Crossplatform GameEngine"
    LANGUAGES CXX C)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(ANDROID)
    add_library(native_app_glue STATIC
        "${ANDROID_NDK}/sources/android/native_app_glue/android_native_app_glue.c"
    )
    target_include_directories(native_app_glue PUBLIC
        "${ANDROID_NDK}/sources/android/native_app_glue"
    )
endif()

option(IS_MONOLITH "Build all modules as static libraries into a single binary" OFF)

if(ANDROID)
    set(IS_MONOLITH ON CACHE BOOL "" FORCE)
endif()

function(DeclareModule NAME TYPE SRCS INCS DEPS IS_ENTRY)
    if(TYPE STREQUAL "LIB")
        add_library(${NAME} STATIC ${SRCS})
        target_include_directories(${NAME} PUBLIC ${INCS})
        set(LINK_VISIBILITY PUBLIC)

    elseif(TYPE STREQUAL "DLL")
        if(IS_MONOLITH AND NOT IS_ENTRY)
            add_library(${NAME} STATIC ${SRCS})
            target_compile_definitions(${NAME} PUBLIC FUZZUM_MONOLITH=1)
        else()
            add_library(${NAME} SHARED ${SRCS})
        endif()
        target_include_directories(${NAME} PUBLIC ${INCS})
        set(LINK_VISIBILITY PUBLIC)

    elseif(TYPE STREQUAL "EXE")
        if(ANDROID)
            add_library(${NAME} SHARED ${SRCS})
            target_link_options(${NAME} PRIVATE "-u" "ANativeActivity_onCreate")
        else()
            add_executable(${NAME} ${SRCS})
        endif()
        target_include_directories(${NAME} PRIVATE ${INCS})
        set(LINK_VISIBILITY PRIVATE)
    endif()

    if(NOT "${DEPS}" STREQUAL "")
        target_link_libraries(${NAME} ${LINK_VISIBILITY} ${DEPS})
    endif()

    if(ANDROID)
        target_link_libraries(${NAME} ${LINK_VISIBILITY} native_app_glue android log)
    endif()
endfunction()

if(DEFINED GAME_PROJECT_DIR AND NOT "${GAME_PROJECT_DIR}" STREQUAL "")
    set(IS_GAME TRUE)
    add_compile_definitions(IS_GAME=1)
    add_subdirectory("${GAME_PROJECT_DIR}" "${CMAKE_BINARY_DIR}/GameProject")
else()
    set(IS_GAME FALSE)
    add_compile_definitions(IS_GAME=0)
endif()

add_subdirectory(Engine/Source)
