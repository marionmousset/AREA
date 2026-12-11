import { Link, Redirect } from 'expo-router';
import { View } from 'react-native';

export default function Index() {
  return (
    <View className="flex-1 items-center justify-center bg-background">
      <Redirect href="/login" />
    </View>
  );
}
