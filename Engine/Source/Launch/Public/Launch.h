#ifdef _WIN32
#define Entry void main()
#elif __ANDROID__
#define Entry void android_main(struct android_app* state)
#endif