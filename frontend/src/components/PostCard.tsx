/**
 * A single post in the feed / discover, modeled on an Instagram post card.
 *
 * Header: author + NATTY/NOT-NATTY tag + overflow menu (hide, block, report).
 * Body: the photo. Footer: Muscle (flexed-arm) reaction and a comments link.
 * Reactions/comments/hide go through TanStack Query mutations.
 */
import { Ionicons } from '@expo/vector-icons';
import { router } from 'expo-router';
import { useState } from 'react';
import { Alert, Image, Pressable, View } from 'react-native';

import { useBlock, useHidePost, useReport, useToggleMuscle } from '../api/hooks';
import type { Post } from '../api/types';
import { useTheme } from '../theme/ThemeContext';
import { NattyTag } from './NattyTag';
import { Card, Text } from './ui';

export function PostCard({ post }: { post: Post }) {
  const { colors, spacing } = useTheme();
  const muscle = useToggleMuscle();
  const hide = useHidePost();
  const block = useBlock();
  const report = useReport();
  const [muscled, setMuscled] = useState(post.muscled_by_me);
  const [count, setCount] = useState(post.muscle_count);

  const onMuscle = () => {
    // Optimistic toggle; the mutation invalidates the feed to reconcile.
    setMuscled((m) => !m);
    setCount((c) => c + (muscled ? -1 : 1));
    muscle.mutate(post.id);
  };

  const openMenu = () => {
    // `Alert` with buttons works on native; each action maps to a safety feature.
    Alert.alert('Post options', `@${post.username}`, [
      { text: 'Hide this post', onPress: () => hide.mutate(post.id) },
      {
        text: 'Block user',
        style: 'destructive',
        onPress: () =>
          block.mutate(post.user_id, {
            onSuccess: () => Alert.alert('Blocked', `You blocked @${post.username}.`),
          }),
      },
      {
        text: 'Report post',
        onPress: () =>
          report.mutate(
            { target_type: 'post', target_id: post.id, reason: 'Inappropriate content' },
            { onSuccess: () => Alert.alert('Reported', 'Our team reviews reports within 24h.') },
          ),
      },
      { text: 'Cancel', style: 'cancel' },
    ]);
  };

  return (
    <Card style={{ marginBottom: spacing.lg }}>
      <View
        style={{
          flexDirection: 'row',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: spacing.md,
        }}
      >
        <Pressable
          accessibilityRole="link"
          accessibilityLabel={`View @${post.username}'s profile`}
          onPress={() => router.push(`/user/${post.username}`)}
          style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}
        >
          <View
            style={{
              width: 36,
              height: 36,
              borderRadius: 18,
              backgroundColor: colors.surfaceAlt,
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Text weight="800">{post.username.charAt(0).toUpperCase()}</Text>
          </View>
          <Text weight="700">@{post.username}</Text>
        </Pressable>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.sm }}>
          <NattyTag source={post.source} />
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Post options"
            onPress={openMenu}
            hitSlop={8}
          >
            <Ionicons name="ellipsis-horizontal" size={20} color={colors.textSecondary} />
          </Pressable>
        </View>
      </View>

      <Image
        source={{ uri: post.image_url }}
        accessibilityLabel={post.caption || `Workout photo from @${post.username}`}
        style={{ width: '100%', aspectRatio: 1, backgroundColor: colors.surfaceAlt }}
        resizeMode="cover"
      />

      <View style={{ padding: spacing.md, gap: spacing.sm }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: spacing.lg }}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={muscled ? 'Remove Muscle reaction' : 'Muscle this post'}
            onPress={onMuscle}
            style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}
          >
            <Ionicons
              name="barbell"
              size={22}
              color={muscled ? colors.muscle : colors.textSecondary}
            />
            <Text weight="700">{count}</Text>
          </Pressable>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="View comments"
            onPress={() => router.push(`/post/${post.id}`)}
            style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}
          >
            <Ionicons name="chatbubble-outline" size={20} color={colors.textSecondary} />
            <Text weight="700">{post.comment_count}</Text>
          </Pressable>
        </View>
        {post.caption ? (
          <Text>
            <Text weight="700">@{post.username} </Text>
            {post.caption}
          </Text>
        ) : null}
      </View>
    </Card>
  );
}
