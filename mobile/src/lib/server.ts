import AsyncStorage from "@react-native-async-storage/async-storage";

const KEY = "serverUrl";
const TIMEOUT_MS = 5000;

export async function getServerUrl() : Promise<string | null> {
    return await AsyncStorage.getItem(KEY);
}

export async function setServerUrl(url : string) : Promise<void> {
    await AsyncStorage.setItem(KEY, url);
}

export async function isUrlReachable(url: string): Promise <boolean> {
    const base = url.trim().replace(/\/+$/, "");
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);

    try {
        const response = await fetch(`${base}/about.json`, { signal: controller.signal });
        return response.ok;
    } catch (error) {
        return false;
    } finally {
        clearTimeout(timer);
    }
}
