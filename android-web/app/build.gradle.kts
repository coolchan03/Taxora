plugins {
    id("com.android.application")
}

// The app is the web build (run `python web/build.py` first) in a WebView. Version comes from the Python package.
val appVersion = Regex("__version__\\s*=\\s*\"([^\"]+)\"")
    .find(file("../../taxora/__version__.py").readText())!!.groupValues[1]
val parts = appVersion.split(".").map { it.toInt() }
val webDist = file("../../web/dist")
val keystore: String? = System.getenv("TAXORA_KEYSTORE")?.takeIf { it.isNotEmpty() }

android {
    namespace = "com.taxora.web"
    compileSdk = 35
    buildToolsVersion = "35.0.0"

    defaultConfig {
        applicationId = "com.taxora.web"   // separate from the native app (com.taxora.mobile)
        minSdk = 26
        targetSdk = 35
        versionCode = parts[0] * 10000 + parts[1] * 100 + parts[2]
        versionName = appVersion
    }

    signingConfigs {
        if (keystore != null) {
            create("owner") {
                storeFile = file(keystore)
                storePassword = System.getenv("TAXORA_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("TAXORA_KEY_ALIAS")
                keyPassword = System.getenv("TAXORA_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            // Without the owner's key the debug key signs, but the app is still a release build: a debuggable one would let
            // anybody with a USB cable read an unlocked client.
            signingConfig = signingConfigs.getByName(if (keystore != null) "owner" else "debug")
        }
    }

    // Lint would download some hundred more packages in every build, and a busy Maven Central then fails the build.
    lint { checkReleaseBuilds = false }

    sourceSets {
        getByName("main") { assets.srcDir(webDist) }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

tasks.named("preBuild") {
    doFirst {
        check(webDist.resolve("build.json").isFile) { "Run `python web/build.py` before building the Android app." }
    }
}
