/**
 * Discover tab: typo-tolerant user search and today's posts from nearby public
 * accounts. Location is opt-in and coarse (the backend only ever stores a
 * city-level geohash), so the map/precise-distance is intentionally absent.
 */
import { router } from 'expo-router';
import { useState } from 'react';
import { FlatList, Pressable, View } from 'react-native';

import { useNearby, useSearch } from '../../src/api/hooks';
import { PostCard } from '../../src/components/PostCard';
import { Card, EmptyState, Screen, Text, TextField } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

export default function Discover() {
  const { colors, spacing } = useTheme();
  const [q, setQ] = useState('');
  const search = useSearch(q);
  const nearby = useNearby();

  const showingSearch = q.trim().length > 0;

  return (
    <Screen>
      <View style={{ padding: spacing.lg, paddingBottom: 0 }}>
        <Text variant="title" style={{ marginBottom: spacing.md }}>
          Discover
        </Text>
        <TextField
          label={undefined}
          value={q}
          onChangeText={setQ}
          placeholder="Search people…"
          autoCapitalize="none"
          accessibilityLabel="Search people"
        />
      </View>

      {showingSearch ? (
        <FlatList
          data={search.data ?? []}
          keyExtractor={(u) => String(u.id)}
          contentContainerStyle={{ padding: spacing.lg, paddingTop: 0 }}
          renderItem={({ item }) => (
            <Pressable
              accessibilityRole="link"
              accessibilityLabel={`Open @${item.username}`}
              onPress={() => router.push(`/user/${item.username}`)}
            >
              <Card style={{ padding: spacing.md, marginBottom: spacing.sm }}>
                <Text weight="700">@{item.username}</Text>
                <Text variant="caption" color={colors.textSecondary}>
                  {item.display_name}
                </Text>
              </Card>
            </Pressable>
          )}
          ListEmptyComponent={
            search.isLoading ? null : (
              <EmptyState icon="search-outline" title="No matches" subtitle={`Nothing for "${q}"`} />
            )
          }
        />
      ) : (
        <FlatList
          data={nearby.data ?? []}
          keyExtractor={(p) => String(p.id)}
          contentContainerStyle={{ padding: spacing.lg, paddingTop: 0, flexGrow: 1 }}
          renderItem={({ item }) => <PostCard post={item} />}
          ListHeaderComponent={
            <Text variant="heading" style={{ marginBottom: spacing.md }}>
              Nearby today
            </Text>
          }
          ListEmptyComponent={
            nearby.isLoading ? null : (
              <EmptyState
                icon="location-outline"
                title="Nothing nearby yet"
                subtitle="Enable location in Profile → Settings to see workouts in your area."
              />
            )
          }
        />
      )}
    </Screen>
  );
}
