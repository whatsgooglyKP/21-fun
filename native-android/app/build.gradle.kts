import java.io.File

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("org.jetbrains.kotlin.plugin.compose")
    id("org.jetbrains.kotlin.plugin.serialization")
}

// Real Firebase config is optional and git-ignored. Without it, release builds run with the
// community features switched off and debug builds talk to the local emulator suite.
val hasGoogleServices = file("google-services.json").exists()
if (hasGoogleServices) apply(plugin = "com.google.gms.google-services")

// The web app (repo root) is the single source of truth for the bank, weights and challenges.
val webRoot: File = rootDir.parentFile
val generatedAssets = layout.buildDirectory.dir("generated/webContent")
val syncWebContent = tasks.register<Sync>("syncWebContent") {
    from(File(webRoot, "app/content/celebrity_bank.json"))
    from(File(webRoot, "app/content/phrase_pool.json"))
    from(File(webRoot, "config/scoring.json"))
    from(File(webRoot, "challenges")) { include("*.json"); into("challenges") }
    into(generatedAssets)
}

// Signing: the existing 21-fun keystore lives OUTSIDE the repo. Passwords come from env vars or a
// password file and are never printed or committed.
val keystorePath = System.getenv("TWENTYONEFUN_KEYSTORE")
    ?: File(webRoot.parentFile, "android-keys/21-fun-release.jks").path
val keystorePassword: String? = System.getenv("TWENTYONEFUN_KEYSTORE_PASSWORD")
    ?: System.getenv("TWENTYONEFUN_KEYSTORE_PASSWORD_FILE")?.let { File(it).takeIf(File::exists)?.readText()?.trim() }
val canSign = File(keystorePath).exists() && !keystorePassword.isNullOrEmpty()

val emulatorHost = (project.findProperty("firebaseEmulatorHost") as String?) ?: "10.0.2.2"

android {
    namespace = "com.whatsgooglykp.twentyonefun.app"
    compileSdk = 36

    defaultConfig {
        applicationId = "com.whatsgooglykp.twentyonefun.app"
        minSdk = 26
        targetSdk = 36
        versionCode = 4
        versionName = "0.1.3"
        buildConfigField("boolean", "HAS_GOOGLE_SERVICES", hasGoogleServices.toString())
        buildConfigField("String", "EMULATOR_HOST", "\"$emulatorHost\"")
    }

    signingConfigs {
        if (canSign) {
            create("upload") {
                storeFile = File(keystorePath)
                storePassword = keystorePassword
                keyAlias = System.getenv("TWENTYONEFUN_KEY_ALIAS") ?: "twentyonefun"
                keyPassword = System.getenv("TWENTYONEFUN_KEY_PASSWORD") ?: keystorePassword
            }
        }
    }

    buildTypes {
        debug {
            buildConfigField("boolean", "USE_EMULATOR", "true")
        }
        release {
            buildConfigField("boolean", "USE_EMULATOR", "false")
            isMinifyEnabled = false
            if (canSign) signingConfig = signingConfigs.getByName("upload")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    buildFeatures {
        compose = true
        buildConfig = true
    }
    sourceSets.getByName("main").assets.srcDir(generatedAssets)
    testOptions {
        unitTests.isIncludeAndroidResources = true
        unitTests.all {
            it.systemProperty("webRoot", webRoot.absolutePath)
            it.systemProperty("screenshotDir", File(rootDir, "docs/screenshots").absolutePath)
            it.maxHeapSize = "3g"
        }
    }
    packaging { resources.excludes += "/META-INF/{AL2.0,LGPL2.1}" }
}

tasks.named("preBuild") { dependsOn(syncWebContent) }

dependencies {
    val composeBom = platform("androidx.compose:compose-bom:2024.12.01")
    implementation(composeBom)
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.activity:activity-compose:1.9.3")
    implementation("androidx.lifecycle:lifecycle-viewmodel-compose:2.8.7")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.8.7")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.ui:ui-tooling-preview")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-core")
    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.8.1")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-play-services:1.10.2")

    implementation(platform("com.google.firebase:firebase-bom:33.7.0"))
    implementation("com.google.firebase:firebase-auth")
    implementation("com.google.firebase:firebase-firestore")
    implementation("com.google.firebase:firebase-storage")

    debugImplementation("androidx.compose.ui:ui-tooling")
    debugImplementation("androidx.compose.ui:ui-test-manifest")

    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.14.1")
    testImplementation(composeBom)
    testImplementation("androidx.compose.ui:ui-test-junit4")
    testImplementation("androidx.test:core:1.6.1")
}
