/**
 * Another user's profile: their stats and photo grid, plus the required safety
 * actions — Follow (or request, for private accounts), Block, and Report. A
 * private account shows a locked state until the follow is accepted.
 */
import { useLocalSearchParams } from 'expo-router';
import { Alert, FlatList, Image, View } from 'react-native';

import { useBlock, useFollow, useProfile, useReport, useUserPosts } from '../../src/api/hooks';
import { NattyTag } from '../../src/components/NattyTag';
import { Button, Card, EmptyState, Screen, Text } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

export default function UserProfile() {
  const { username } = useLocalSearchParams<{ username: string }>();
  const { colors, spacing, radius } = useTheme();
  const profile = useProfile(username);
  const posts = useUserPosts(username);
  const follow = useFollow();
  const block = useBlock();
  const report = useReport();

  if (profile.isLoading || !profile.data) {
    return (
      <Screen>
        <EmptyState icon="person-outline" title="Loading…" />
      </Screen>
    );
  }

  const u = profile.data;
  const isPrivateLocked = u.is_private && posts.isError;

  const onBlock = () =>
    Alert.alert('Block user', `Block @${u.username}? They won't be able to interact with you.`, [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Block',
        style: 'destructive',
        onPress: () => block.mutate(u.id, { onSuccess: () => Alert.alert('Blocked') }),
      },
    ]);

  const onReport = () =>
    report.mutate(
      { target_type: 'profile', target_id: u.id, reason: 'Inappropriate profile' },
      { onSuccess: () => Alert.alert('Reported', 'Our team reviews reports within 24h.') },
    );

  return (
    <Screen>
      <FlatList
        data={isPrivateLocked ? [] : posts.data ?? []}
        keyExtractor={(p) => String(p.id)}
        numColumns={3}
        contentContainerStyle={{ padding: spacing.lg }}
        columnWrapperStyle={{ gap: spacing.xs }}
        ListHeaderComponent={
          <View style={{ gap: spacing.lg, marginBottom: spacing.lg }}>
            <View style={{ alignItems: 'center', gap: spacing.xs }}>
              <Text variant="heading">{u.display_name}</Text>
              <Text color={colors.textSecondary}>@{u.username}</Text>
              {u.bio ? <Text style={{ textAlign: 'center' }}>{u.bio}</Text> : null}
              {u.workout_schedule ? (
                <Text variant="caption" color={colors.textSecondary}>
                  🗓 {u.workout_schedule}
                </Text>
              ) : null}
            </View>

            <View style={{ flexDirection: 'row', gap: spacing.md }}>
              <Card style={{ flex: 1, alignItems: 'center', padding: spacing.md }}>
                <Text variant="heading" color={colors.muscle}>{u.streak}</Text>
                <Text variant="caption" color={colors.textSecondary}>Day streak</Text>
              </Card>
              <Card style={{ flex: 1, alignItems: 'center', padding: spacing.md }}>
                <Text variant="heading">{u.days_worked_out}</Text>
                <Text variant="caption" color={colors.textSecondary}>Days Worked Out</Text>
              </Card>
            </View>

            <Button
              title={u.is_private ? 'Request to follow' : 'Follow'}
              icon="person-add"
              onPress={() =>
                follow.mutate(u.id, {
                  onSuccess: () =>
                    Alert.alert(u.is_private ? 'Request sent' : `Following @${u.username}`),
                })
              }
            />
            <View style={{ flexDirection: 'row', gap: spacing.sm }}>
              <View style={{ flex: 1 }}>
                <Button title="Block" variant="secondary" icon="ban" onPress={onBlock} />
              </View>
              <View style={{ flex: 1 }}>
                <Button title="Report" variant="ghost" icon="flag-outline" onPress={onReport} />
              </View>
            </View>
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
          isPrivateLocked ? (
            <EmptyState icon="lock-closed" title="This account is private" subtitle="Follow to see their workouts." />
          ) : posts.isLoading ? null : (
            <EmptyState icon="images-outline" title="No posts yet" />
          )
        }
      />
    </Screen>
  );
}
