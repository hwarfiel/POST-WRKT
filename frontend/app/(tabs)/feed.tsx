/**
 * Feed tab: today's posts from people you follow (newest first).
 *
 * Because a brand-new user follows nobody, an empty feed shows an onboarding
 * state with suggested accounts to follow (served by the backend) plus the
 * NATTY/NOT-NATTY definition — so the feed never just looks broken.
 */
import { router } from 'expo-router';
import { FlatList, Pressable, RefreshControl, View } from 'react-native';

import { useFeed, useFollow } from '../../src/api/hooks';
import type { UserSummary } from '../../src/api/types';
import { PostCard } from '../../src/components/PostCard';
import { Button, Card, EmptyState, Screen, Text } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

export default function Feed() {
  const { colors, spacing } = useTheme();
  const { data, isLoading, refetch, isRefetching } = useFeed();
  const follow = useFollow();

  const posts = data?.posts ?? [];
  const suggestions = data?.suggestions ?? [];

  return (
    <Screen>
      <View style={{ paddingHorizontal: spacing.lg, paddingVertical: spacing.md }}>
        <Text variant="title">POST-WRKT</Text>
      </View>

      <FlatList
        data={posts}
        keyExtractor={(p) => String(p.id)}
        contentContainerStyle={{ padding: spacing.lg, paddingTop: 0, flexGrow: 1 }}
        refreshControl={
          <RefreshControl refreshing={isRefetching} onRefresh={refetch} tintColor={colors.accent} />
        }
        renderItem={({ item }) => <PostCard post={item} />}
        ListEmptyComponent={
          isLoading ? null : (
            <View style={{ gap: spacing.lg }}>
              <EmptyState
                icon="barbell-outline"
                title="No posts yet today"
                subtitle="Follow people to fill your feed — or post your own workout."
              />
              <Card style={{ padding: spacing.lg, gap: spacing.xs }}>
                <Text weight="700">What do the tags mean?</Text>
                <Text color={colors.natty} weight="700">NATTY = shot live in-app.</Text>
                <Text color={colors.notNatty} weight="700">NOT-NATTY = uploaded from your library.</Text>
                <Text variant="caption" color={colors.textSecondary}>
                  The badge is a proxy for authenticity, not proof — it isn&apos;t tamper-proof.
                </Text>
              </Card>

              {suggestions.length > 0 ? (
                <View style={{ gap: spacing.sm }}>
                  <Text variant="heading">Suggested for you</Text>
                  {suggestions.map((u: UserSummary) => (
                    <Card
                      key={u.id}
                      style={{
                        flexDirection: 'row',
                        alignItems: 'center',
                        justifyContent: 'space-between',
                        padding: spacing.md,
                      }}
                    >
                      <Pressable
                        accessibilityRole="link"
                        onPress={() => router.push(`/user/${u.username}`)}
                      >
                        <Text weight="700">@{u.username}</Text>
                        <Text variant="caption" color={colors.textSecondary}>
                          {u.display_name}
                        </Text>
                      </Pressable>
                      <Button
                        title="Follow"
                        variant="secondary"
                        onPress={() => follow.mutate(u.id)}
                      />
                    </Card>
                  ))}
                </View>
              ) : null}
            </View>
          )
        }
      />
    </Screen>
  );
}
