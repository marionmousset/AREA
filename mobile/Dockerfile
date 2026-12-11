# Builds the Android APK of the mobile client.
# The `mobile` service in docker-compose.yml runs it: the image builds the APK,
# and on start the container copies it into the `apk` volume, then exits.

FROM node:22-bookworm

# --- 1. Java + Android SDK -------------------------------------------------
# Gradle needs a JDK (17, required by the Android Gradle Plugin).
ENV ANDROID_HOME=/opt/android-sdk
ENV PATH="${PATH}:${ANDROID_HOME}/cmdline-tools/latest/bin:${ANDROID_HOME}/platform-tools"

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jdk-headless unzip wget \
    && rm -rf /var/lib/apt/lists/*

# Android command-line tools (contains sdkmanager).
RUN mkdir -p ${ANDROID_HOME}/cmdline-tools \
    && wget -q https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip -O /tmp/tools.zip \
    && unzip -q /tmp/tools.zip -d ${ANDROID_HOME}/cmdline-tools \
    && mv ${ANDROID_HOME}/cmdline-tools/cmdline-tools ${ANDROID_HOME}/cmdline-tools/latest \
    && rm /tmp/tools.zip

# Accept the licences. Gradle then downloads by itself the platform and
# build-tools versions the project asks for: no version to keep in sync here.
RUN yes | sdkmanager --licenses > /dev/null \
    && sdkmanager "platform-tools"

# --- 2. JS dependencies (cached layer) -------------------------------------
# Built from the repository root (npm workspaces): the root lock file and the
# shared packages (@area/api-client) live outside mobile/.
# npm needs the package.json of every workspace listed in the lock file.
WORKDIR /app
COPY package.json package-lock.json ./
COPY mobile/package.json mobile/
COPY web/package.json web/
COPY packages/api-client/package.json packages/api-client/
RUN npm ci -w mobile

# --- 3. Source code -------------------------------------------------------
# mobile/Dockerfile.dockerignore keeps out node_modules, android/, .env, keystores...
COPY packages/ packages/
COPY mobile/ mobile/
WORKDIR /app/mobile

# --- 4. Native Android project + APK -------------------------------------------
ENV NODE_ENV=production
RUN npx expo prebuild --platform android --no-install --clean

WORKDIR /app/mobile/android
# --no-daemon: no background Gradle process left in the image.
RUN ./gradlew assembleRelease --no-daemon

# --- 5. Deliver the APK -------------------------------------------------------
# Copied at *runtime*: the volume is mounted on /output when the container starts,
# so a file written there at build time would be hidden by the volume.
CMD ["sh", "-c", "mkdir -p /output && cp app/build/outputs/apk/release/app-release.apk /output/client.apk && echo 'APK ready: /output/client.apk'"]
