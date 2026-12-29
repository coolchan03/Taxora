plugins {
    id("com.android.application")
}

// The app is the web build (run `python web/build.py` first) in a WebView. Version comes from the Python package.
val appVersion = Regex("__version__\\s*=\\s*\"([^\"]+)\"")
    .find(file("../../taxora/__version__.py").readText())!!.groupValues[1]
val parts = appVersion.split(".").map { it.toInt() }
val webDist = file("../../web/dist")
val keystore: String? = System.getenv("TAXORA_KEYSTORE")?.takeIf { it.isNotEmpty() }
val signingEnvNames = listOf("TAXORA_KEYSTORE_PASSWORD", "TAXORA_KEY_ALIAS", "TAXORA_KEY_PASSWORD")
val ownerSigningComplete = keystore != null && signingEnvNames.all { !System.getenv(it).isNullOrBlank() }
if (System.getenv("TAXORA_REQUIRE_OWNER_SIGNING") == "1" && !ownerSigningComplete) {
    throw org.gradle.api.GradleException(
        "TAXORA_REQUIRE_OWNER_SIGNING=1 is set, but owner signing is not configured. " +
            "Set TAXORA_KEYSTORE, TAXORA_KEYSTORE_PASSWORD, TAXORA_KEY_ALIAS and TAXORA_KEY_PASSWORD. " +
            "A debug-signed APK cannot update in place. See docs/WEB_AND_ANDROID.md.")
}
if (keystore != null && !ownerSigningComplete) {
    throw org.gradle.api.GradleException(
        "TAXORA_KEYSTORE is set, but one of TAXORA_KEYSTORE_PASSWORD, TAXORA_KEY_ALIAS or " +
            "TAXORA_KEY_PASSWORD is missing. Set all four signing variables, or unset TAXORA_KEYSTORE.")
}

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
        if (ownerSigningComplete) {
            create("owner") {
                storeFile = file(keystore!!)
                storePassword = System.getenv("TAXORA_KEYSTORE_PASSWORD")
                keyAlias = System.getenv("TAXORA_KEY_ALIAS")
                keyPassword = System.getenv("TAXORA_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            // Without the owner's key (and without TAXORA_REQUIRE_OWNER_SIGNING=1) the debug key signs,
            // but the app is still a release build: a debuggable one would let anybody with a USB cable
            // read an unlocked client. A debug-signed release cannot update an owner-signed app in place.
            signingConfig = signingConfigs.getByName(if (ownerSigningComplete) "owner" else "debug")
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
