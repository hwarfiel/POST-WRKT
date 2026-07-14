import { Stack } from 'expo-router';

// Auth stack (login / signup). Headerless; screens render their own branding.
export default function AuthLayout() {
  return <Stack screenOptions={{ headerShown: false }} />;
}
