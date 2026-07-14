/**
 * Profile tab (the signed-in user's own profile) + settings.
 *
 * Shows the two headline stats — Streak (consecutive local days) and Days Worked
 * Out (total posts) — plus the user's photo grid. Settings cover appearance
 * (light/dark/system), opt-in coarse location for Discover, logout, and the
 * permanent account-deletion flow (double confirmation, actual data deletion).
 */
import * as Location from 'expo-location';
import { router } from 'expo-router';
import { Alert, FlatList, Image, Pressable, View } from 'react-native';

import { api } from '../../src/api/client';
import { useUserPosts } from '../../src/api/hooks';
import { useAuth } from '../../src/auth/AuthContext';
import { NattyTag } from '../../src/components/NattyTag';
import { Button, Card, EmptyState, Screen, Text } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

export default function Profile() {
  const { colors, spacing, radius, mode, setMode } = useTheme();
  const { user, logout, refreshUser } = useAuth();
  const posts = useUserPosts(user?.username ?? '');

  if (!user) return null;

  const enableLocation = async () => {
    // Opt-in only; we request coarse permission and send lat/lng once. The
    // backend immediately reduces it to a city-level geohash and discards the
    // precise coordinates.
    const { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('Location off', 'Discover nearby needs location permission.');
      return;
    }
    const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Low });
    await api.post('/discover/location', { lat: pos.coords.latitude, lng: pos.coords.longitude });
    Alert.alert('Location set', 'Stored at city level only — never your exact position.');
  };

  const confirmDelete = () => {
    Alert.alert(
      'Delete account?',
      'This is permanent and cannot be undone. Your posts, comments, and data will be removed.',
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: () =>
            // Second confirmation before the destructive call.
            Alert.alert('Are you absolutely sure?', 'Type-safe double check — this cannot be undone.', [
              { text: 'Keep my account', style: 'cancel' },
              {
                text: 'Permanently delete',
                style: 'destructive',
                onPress: async () => {
                  await api.del('/me', { confirm: 'DELETE' });
                  await logout();
                  router.replace('/(auth)/login');
                },
              },
            ]),
        },
      ],
    );
  };

  const ModeButton = ({ value, label }: { value: typeof mode; label: string }) => (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected: mode === value }}
      onPress={() => setMode(value)}
      style={{
        flex: 1,
        paddingVertical: spacing.sm,
        alignItems: 'center',
        borderRadius: radius.sm,
        backgroundColor: mode === value ? colors.accent : colors.surfaceAlt,
      }}
    >
      <Text color={mode === value ? colors.onAccent : colors.textPrimary} weight="700">
        {label}
      </Text>
    </Pressable>
  );

  return (
    <Screen>
      <FlatList
        data={posts.data ?? []}
        keyExtractor={(p) => String(p.id)}
        numColumns={3}
        contentContainerStyle={{ padding: spacing.lg }}
        columnWrapperStyle={{ gap: spacing.xs }}
        ListHeaderComponent={
          <View style={{ gap: spacing.lg, marginBottom: spacing.lg }}>
            <View style={{ alignItems: 'center', gap: spacing.xs }}>
              <View
                style={{
                  width: 80,
                  height: 80,
                  borderRadius: 40,
                  backgroundColor: colors.surfaceAlt,
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <Text variant="title">{user.username.charAt(0).toUpperCase()}</Text>
              </View>
              <Text variant="heading">{user.display_name}</Text>
              <Text color={colors.textSecondary}>@{user.username}</Text>
              {user.bio ? <Text style={{ textAlign: 'center' }}>{user.bio}</Text> : null}
            </View>

            <View style={{ flexDirection: 'row', gap: spacing.md }}>
              <Card style={{ flex: 1, alignItems: 'center', padding: spacing.md }}>
                <Text variant="title" color={colors.muscle}>
                  {user.streak}
                </Text>
                <Text variant="caption" color={colors.textSecondary}>
                  Day streak
                </Text>
              </Card>
              <Card style={{ flex: 1, alignItems: 'center', padding: spacing.md }}>
                <Text variant="title">{user.days_worked_out}</Text>
                <Text variant="caption" color={colors.textSecondary}>
                  Days Worked Out
                </Text>
              </Card>
            </View>

            <Card style={{ padding: spacing.md, gap: spacing.md }}>
              <Text weight="700">Appearance</Text>
              <View style={{ flexDirection: 'row', gap: spacing.sm }}>
                <ModeButton value="system" label="System" />
                <ModeButton value="light" label="Light" />
                <ModeButton value="dark" label="Dark" />
              </View>
            </Card>

            <Button title="Enable nearby (coarse location)" variant="secondary" icon="location" onPress={enableLocation} />
            <Button title="Refresh profile" variant="ghost" icon="refresh" onPress={refreshUser} />
            <Button title="Log out" variant="ghost" icon="log-out-outline" onPress={logout} />
            <Button title="Delete account" variant="danger" icon="trash-outline" onPress={confirmDelete} />

            <Text variant="heading" style={{ marginTop: spacing.md }}>
              Your posts
            </Text>
          </View>
        }
        renderItem={({ item }) => (
          <View style={{ flex: 1 / 3, aspectRatio: 1, marginBottom: spacing.xs }}>
            <Image
              source={{ uri: item.thumb_url }}
              style={{ width: '100%', height: '100%', borderRadius: radius.sm, backgroundColor: colors.surfaceAlt }}
            />
            <View style={{ position: 'absolute', bottom: 4, left: 4 }}>
              <NattyTag source={item.source} />
            </View>
          </View>
        )}
        ListEmptyComponent={
          posts.isLoading ? null : (
            <EmptyState icon="images-outline" title="No posts yet" subtitle="Your workout photos will appear here." />
          )
        }
      />
    </Screen>
  );
}
