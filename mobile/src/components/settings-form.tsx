import {useTranslation} from "react-i18next";
import {useEffect, useState} from "react";
import {ActivityIndicator, Text, View, TextInput, ScrollView, Pressable} from "react-native";
import { SafeAreaView } from 'react-native-safe-area-context';
import { getServerUrl, setServerUrl, isUrlReachable } from "@/lib/server";

type Status = 'idle' | 'loading' | 'saved' | 'error';

export default function SettingsForm() {
    const {t} = useTranslation();
    const [url, setUrl] = useState("");
    const [status, setStatus] = useState<Status>('idle');

    useEffect(() => {
        getServerUrl().then((savedUrl) => {
            setUrl(savedUrl || "");
        });
    }, [])

    function handleChangeText(text: string) {
        setUrl(text);
        setStatus('idle');
    }

    async function handleSave() {
        setStatus('loading');
        if (await isUrlReachable(url)) {
            await setServerUrl(url.trim().replace(/\/+$/, ""));
            setStatus('saved');
        } else {
            setStatus('error');
        }
    }

    return (
        <SafeAreaView style={{ flex: 1 }} edges={['top', 'bottom']}>
            <ScrollView className="flex-1 bg-background" contentContainerClassName="p-6 gap-6">
                <View className="gap-3 rounded-lg bg-card p-4 border border-border">
                <Text className="text-lg font-bold text-card-foreground">{t('settings.title')}</Text>
                <Text className="text-base text-muted-foreground">{t('settings.adress.title')}</Text>
                <TextInput
                    className="w-full rounded-md border border-input bg-background p-3 text-foreground focus:border-ring"
                    placeholder={t('settings.adress.placeholder')}
                    placeholderTextColor="hsl(208 12% 38%)"
                    value={url}
                    onChangeText={handleChangeText}
                    autoCapitalize="none"
                    autoCorrect={false}
                    keyboardType="url"
                />
                <Pressable
                    className="items-center rounded-md bg-primary px-4 py-3 active:opacity-80 disabled:opacity-50"
                    onPress={handleSave}
                    disabled={status === 'loading' || url.trim() === ""}
                    accessibilityRole="button"
                >
                    {status === 'loading'
                        ? <ActivityIndicator color="hsl(76 35.5% 93.9%)" />
                        : <Text className="font-semibold text-primary-foreground">{t('settings.adress.button')}</Text>}
                </Pressable>
                {status === 'loading' && (
                    <Text className="text-sm text-muted-foreground" accessibilityLiveRegion="polite">
                        {t('settings.adress.loading')}
                    </Text>
                )}
                {status === 'saved' && (
                    <Text className="text-sm text-foreground" accessibilityLiveRegion="polite">
                        {t('settings.adress.saved')}
                    </Text>
                )}
                {status === 'error' && (
                    <Text className="text-sm text-destructive" accessibilityLiveRegion="assertive">
                        {t('settings.adress.unreachable')}
                    </Text>
                )}
                </View>
            </ScrollView>
        </SafeAreaView>
    )
}
