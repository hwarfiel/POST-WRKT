/**
 * Post detail: the post card plus its comment thread and a composer. Comments
 * are core to engagement (BeReal-style). Adding a comment notifies the author
 * server-side and invalidates the thread + feed caches.
 */
import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { FlatList, View } from 'react-native';

import { api } from '../../src/api/client';
import { useAddComment, useComments } from '../../src/api/hooks';
import type { Post } from '../../src/api/types';
import { Button, Screen, Text, TextField } from '../../src/components/ui';
import { PostCard } from '../../src/components/PostCard';
import { useTheme } from '../../src/theme/ThemeContext';
import { useQuery } from '@tanstack/react-query';

export default function PostDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const postId = Number(id);
  const { colors, spacing } = useTheme();
  const [body, setBody] = useState('');

  const post = useQuery({
    queryKey: ['post', postId],
    queryFn: () => api.get<Post>(`/posts/${postId}`),
  });
  const comments = useComments(postId);
  const addComment = useAddComment(postId);

  const submit = () => {
    if (!body.trim()) return;
    addComment.mutate(body.trim(), { onSuccess: () => setBody('') });
  };

  return (
    <Screen>
      <FlatList
        data={comments.data ?? []}
        keyExtractor={(c) => String(c.id)}
        contentContainerStyle={{ padding: spacing.lg }}
        ListHeaderComponent={
          <View style={{ gap: spacing.md }}>
            {post.data ? <PostCard post={post.data} /> : null}
            <Text variant="heading">Comments</Text>
          </View>
        }
        renderItem={({ item }) => (
          <View style={{ paddingVertical: spacing.sm }}>
            <Text>
              <Text weight="700">@{item.username} </Text>
              {item.body}
            </Text>
          </View>
        )}
        ListEmptyComponent={
          comments.isLoading ? null : (
            <Text color={colors.textSecondary} style={{ paddingVertical: spacing.md }}>
              No comments yet. Be the first.
            </Text>
          )
        }
      />
      <View
        style={{
          flexDirection: 'row',
          gap: spacing.sm,
          padding: spacing.md,
          borderTopWidth: 1,
          borderTopColor: colors.border,
          alignItems: 'flex-end',
        }}
      >
        <View style={{ flex: 1 }}>
          <TextField
            value={body}
            onChangeText={setBody}
            placeholder="Add a comment…"
            accessibilityLabel="Add a comment"
          />
        </View>
        <Button title="Send" onPress={submit} loading={addComment.isPending} />
      </View>
    </Screen>
  );
}
