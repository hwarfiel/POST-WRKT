/**
 * Entry route. Waits for auth to resolve, then redirects to the main tabs
 * (authenticated) or the login screen (guest). Shows a branded splash spinner
 * while tokens are loaded and /me is fetched.
 */
import { Redirect } from 'expo-router';
import { ActivityIndicator, View } from 'react-native';

import { useAuth } from '../src/auth/AuthContext';
import { useTheme } from '../src/theme/ThemeContext';

export default function Index() {
  const { status } = useAuth();
  const { colors } = useTheme();

  if (status === 'loading') {
    return (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: colors.background }}>
        <ActivityIndicator color={colors.accent} size="large" />
      </View>
    );
  }

  return <Redirect href={status === 'authed' ? '/(tabs)/feed' : '/(auth)/login'} />;
}
