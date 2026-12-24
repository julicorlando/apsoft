import java.util.Base64

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Assinatura: usa a chave do repositório (secrets ANDROID_KEYSTORE_*) quando existir;
// senão, usa a chave de depuração versionada em app/keystore (mesma chave em todo build,
// para o app poder ser atualizado por cima sem desinstalar).
fun env(nome: String): String? = System.getenv(nome)?.takeIf { it.isNotBlank() }

val ksBase64 = env("ANDROID_KEYSTORE_BASE64")
val ksFile = if (ksBase64 != null) {
    File(layout.buildDirectory.get().asFile, "release.jks").also {
        it.parentFile.mkdirs(); it.writeBytes(Base64.getDecoder().decode(ksBase64.trim()))
    }
} else file("keystore/apsoft-debug.jks")

android {
    namespace = "dev.apsoft.admin"
    compileSdk = 35

    defaultConfig {
        applicationId = "dev.apsoft.admin"
        minSdk = 26
        targetSdk = 35
        versionCode = (env("GITHUB_RUN_NUMBER") ?: "1").toInt()
        versionName = "1.0.${env("GITHUB_RUN_NUMBER") ?: "0"}"
        buildConfigField("String", "PAINEL_URL", "\"https://admin.apsoft.dev.br/\"")
        buildConfigField("String", "PAINEL_HOST", "\"admin.apsoft.dev.br\"")
    }

    signingConfigs {
        create("apsoft") {
            storeFile = ksFile
            storePassword = env("ANDROID_KEYSTORE_PASSWORD") ?: "android"
            keyAlias = env("ANDROID_KEY_ALIAS") ?: "androiddebugkey"
            keyPassword = env("ANDROID_KEY_PASSWORD") ?: "android"
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            signingConfig = signingConfigs.getByName("apsoft")
        }
        debug { signingConfig = signingConfigs.getByName("apsoft") }
    }
    buildFeatures { buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.activity:activity-ktx:1.9.3")
    implementation("androidx.swiperefreshlayout:swiperefreshlayout:1.1.0")
    implementation("androidx.webkit:webkit:1.12.1")
    implementation("androidx.core:core-splashscreen:1.0.1")
}
