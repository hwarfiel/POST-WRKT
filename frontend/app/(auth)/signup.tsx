/**
 * Signup screen. Collects email, username, password, and date of birth (the
 * 17+ age gate), and requires explicit acceptance of the EULA / Terms / Privacy
 * Policy — all enforced server-side too. Device timezone is captured so the
 * backend can compute the daily post window and streaks in local time.
 */
import { Link, router } from 'expo-router';
import { useState } from 'react';
import { Image, Pressable, View } from 'react-native';

import { ApiError } from '../../src/api/client';
import { useAuth } from '../../src/auth/AuthContext';
import { Button, Screen, Text, TextField } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

const DOB_PATTERN = /^\d{4}-\d{2}-\d{2}$/;

export default function Signup() {
  const { signup } = useAuth();
  const { colors, spacing, radius } = useTheme();
  const [form, setForm] = useState({
    email: '',
    username: '',
    password: '',
    date_of_birth: '',
    display_name: '',
  });
  const [acceptLegal, setAcceptLegal] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const set = (k: keyof typeof form) => (v: string) => setForm((f) => ({ ...f, [k]: v }));

  const onSubmit = async () => {
    setError(null);
    if (!DOB_PATTERN.test(form.date_of_birth)) {
      setError('Enter your date of birth as YYYY-MM-DD.');
      return;
    }
    if (!acceptLegal) {
      setError('You must accept the EULA, Terms, and Privacy Policy.');
      return;
    }
    setLoading(true);
    try {
      const timezone =
        Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC';
      await signup({
        ...form,
        email: form.email.trim(),
        username: form.username.trim(),
        display_name: form.display_name.trim() || form.username.trim(),
        timezone,
        accept_legal: true,
      });
      router.replace('/(tabs)/feed');
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'Something went wrong');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Screen scroll>
      <View style={{ alignItems: 'center', marginVertical: spacing.xl, gap: spacing.xs }}>
        <Image
          source={require('../../assets/logo.png')}
          style={{ width: 72, height: 72, borderRadius: 16 }}
          accessibilityLabel="POST-WRKT logo"
        />
        <Text variant="title">Create account</Text>
        <Text color={colors.textSecondary}>You must be 17 or older.</Text>
      </View>

      <TextField label="Email" value={form.email} onChangeText={set('email')} autoCapitalize="none" keyboardType="email-address" placeholder="you@example.com" />
      <TextField label="Username" value={form.username} onChangeText={set('username')} autoCapitalize="none" placeholder="gymrat" />
      <TextField label="Display name (optional)" value={form.display_name} onChangeText={set('display_name')} placeholder="Alex" />
      <TextField label="Password" value={form.password} onChangeText={set('password')} secureTextEntry placeholder="Min 8 chars, incl. a number" />
      <TextField label="Date of birth" value={form.date_of_birth} onChangeText={set('date_of_birth')} placeholder="YYYY-MM-DD" keyboardType="numbers-and-punctuation" />

      <Pressable
        accessibilityRole="checkbox"
        accessibilityState={{ checked: acceptLegal }}
        accessibilityLabel="Accept the EULA, Terms of Service, and Privacy Policy"
        onPress={() => setAcceptLegal((v) => !v)}
        style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm, marginVertical: spacing.md }}
      >
        <View
          style={{
            width: 24,
            height: 24,
            borderRadius: radius.sm,
            borderWidth: 2,
            borderColor: acceptLegal ? colors.accent : colors.border,
            backgroundColor: acceptLegal ? colors.accent : 'transparent',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {acceptLegal ? <Text color={colors.onAccent} weight="800">✓</Text> : null}
        </View>
        <Text style={{ flex: 1 }} color={colors.textSecondary}>
          I agree to the EULA, Terms of Service, and Privacy Policy, and I&apos;m 17+.
        </Text>
      </Pressable>

      {error ? (
        <Text color={colors.danger} style={{ marginBottom: spacing.md }}>
          {error}
        </Text>
      ) : null}

      <Button title="Sign up" onPress={onSubmit} loading={loading} />

      <View style={{ flexDirection: 'row', justifyContent: 'center', marginTop: spacing.lg, gap: 6 }}>
        <Text color={colors.textSecondary}>Already have an account?</Text>
        <Link href="/(auth)/login" accessibilityRole="link">
          <Text color={colors.accent} weight="700">
            Log in
          </Text>
        </Link>
      </View>
    </Screen>
  );
}
