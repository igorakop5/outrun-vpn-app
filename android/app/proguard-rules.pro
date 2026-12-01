# Сохраняем классы и сигнатуры для JNI / Flutter плагинов (shared_preferences_android, jni_flutter, hev-socks5-tunnel)
-keep class hev.htproxy.** { *; }
-keep class kotlin.coroutines.** { *; }
-keep interface kotlin.coroutines.** { *; }
-keep class io.flutter.plugins.** { *; }
-keep interface io.flutter.plugins.** { *; }
-keep class com.github.dart_lang.jni.** { *; }
-keepattributes Signature,InnerClasses,EnclosingMethod,Exceptions,RuntimeVisibleAnnotations
