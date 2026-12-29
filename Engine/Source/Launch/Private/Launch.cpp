#include "Launch.h"

#ifdef __ANDROID__
#include <android_native_app_glue.h>
#endif
#include <cstdio>

Entry
{
    printf("HelloWorld");
}