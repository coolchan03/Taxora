plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
}

// Defaults are the 1.0.12 debug build. The in-place upgrade check overrides both with -P properties.
val taxoraVersionCode = (project.findProperty("taxoraVersionCode") as String?)?.toIntOrNull() ?: 10012
val taxoraVersionName = (project.findProperty("taxoraVersionName") as String?)?.takeIf { it.isNotBlank() } ?: "1.0.12-debug"
// The owner's keystore path from the environment (never committed). Same variables as the web wrapper workflow.
val keystore: String? = System.getenv("TAXORA_KEYSTORE")?.takeIf { it.isNotEmpty() }
val signingEnvNames = listOf("TAXORA_KEYSTORE_PASSWORD", "TAXORA_KEY_ALIAS", "TAXORA_KEY_PASSWORD")
val ownerSigningComplete = keystore != null && signingEnvNames.all { !System.getenv(it).isNullOrBlank() }
if (System.getenv("TAXORA_REQUIRE_OWNER_SIGNING") == "1" && !ownerSigningComplete) {
    throw org.gradle.api.GradleException(
        "TAXORA_REQUIRE_OWNER_SIGNING=1 is set, but owner signing is not configured. " +
            "Set TAXORA_KEYSTORE, TAXORA_KEYSTORE_PASSWORD, TAXORA_KEY_ALIAS and TAXORA_KEY_PASSWORD. " +
            "A debug-signed APK cannot update in place. See docs/ANDROID_APP.md.")
}
if (keystore != null && !ownerSigningComplete) {
    throw org.gradle.api.GradleException(
        "TAXORA_KEYSTORE is set, but one of TAXORA_KEYSTORE_PASSWORD, TAXORA_KEY_ALIAS or " +
            "TAXORA_KEY_PASSWORD is missing. Set all four signing variables, or unset TAXORA_KEYSTORE.")
}

android {
    namespace = "com.taxora.mobile"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.taxora.mobile"
        minSdk = 26
        targetSdk = 35
        versionCode = taxoraVersionCode
        versionName = taxoraVersionName
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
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
            // With the owner's key the release APK updates in place. Without it (and without
            // TAXORA_REQUIRE_OWNER_SIGNING=1) the runner's debug key signs a local/test release build only;
            // that key changes on every runner, so it cannot update in place.
            signingConfig = signingConfigs.getByName(if (ownerSigningComplete) "owner" else "debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    buildFeatures {
        compose = true
    }

    testOptions {
        unitTests {
            isIncludeAndroidResources = true
            all { test ->
                test.systemProperty("roborazzi.test.record", "true")
                test.systemProperty("robolectric.pixelCopyRenderMode", "hardware")
                test.maxHeapSize = "2g"
            }
        }
    }

    packaging {
        resources {
            excludes += "/META-INF/{AL2.0,LGPL2.1}"
        }
    }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2024.12.01"))
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.lifecycle:lifecycle-runtime-ktx:2.8.7")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-graphics")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.animation:animation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    debugImplementation("androidx.compose.ui:ui-tooling")
    debugImplementation("androidx.compose.ui:ui-test-manifest")
    testImplementation("junit:junit:4.13.2")
    testImplementation("androidx.compose.ui:ui-test-junit4")
    testImplementation("androidx.test.ext:junit:1.2.1")
    testImplementation("org.robolectric:robolectric:4.14.1")
    testImplementation("io.github.takahirom.roborazzi:roborazzi:1.50.0")
    testImplementation("io.github.takahirom.roborazzi:roborazzi-compose:1.50.0")
    androidTestImplementation("androidx.test.ext:junit:1.2.1")
    androidTestImplementation("androidx.test:runner:1.6.2")
}
