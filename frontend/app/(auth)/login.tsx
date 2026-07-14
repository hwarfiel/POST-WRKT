/**
 * Login screen. Email + password → tokens (stored securely) → main tabs.
 * Surfaces the server's error detail (e.g. invalid credentials, lockout).
 */
import { Link, router } from 'expo-router';
import { useState } from 'react';
import { Image, View } from 'react-native';

import { ApiError } from '../../src/api/client';
import { useAuth } from '../../src/auth/AuthContext';
import { Button, Screen, Text, TextField } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

export default function Login() {
  const { login } = useAuth();
  const { colors, spacing } = useTheme();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const onSubmit = async () => {
    setError(null);
    setLoading(true);
    try {
      await login(email.trim(), password);
      router.replace('/(tabs)/feed');
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen scroll>
      <View style={{ alignItems: 'center', marginVertical: spacing.xxl, gap: spacing.sm }}>
        <Image
          source={require('../../assets/logo.png')}
          style={{ width: 96, height: 96, borderRadius: 20 }}
          accessibilityLabel="POST-WRKT logo"
        />
        <Text variant="title">POST-WRKT</Text>
        <Text color={colors.textSecondary}>Post one workout a day.</Text>
      </View>

      <TextField
        label="Email"
        value={email}
        onChangeText={setEmail}
        autoCapitalize="none"
        keyboardType="email-address"
        textContentType="emailAddress"
        placeholder="you@example.com"
      />
      <TextField
        label="Password"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
        textContentType="password"
        placeholder="••••••••"
      />

      {error ? (
        <Text color={colors.danger} style={{ marginBottom: spacing.md }}>
          {error}
        </Text>
      ) : null}

      <Button title="Log in" onPress={onSubmit} loading={loading} />

      <View style={{ flexDirection: 'row', justifyContent: 'center', marginTop: spacing.lg, gap: 6 }}>
        <Text color={colors.textSecondary}>New here?</Text>
        <Link href="/(auth)/signup" accessibilityRole="link">
          <Text color={colors.accent} weight="700">
            Create an account
          </Text>
        </Link>
      </View>
    </Screen>
  );
}
