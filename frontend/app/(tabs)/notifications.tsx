/**
 * Notifications tab: the in-app notification center that mirrors pushes
 * (muscles, comments, new followers, follow requests/accepts, reminders).
 * Opening the tab marks everything read.
 */
import { useEffect } from 'react';
import { FlatList, View } from 'react-native';

import { Ionicons } from '@expo/vector-icons';
import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '../../src/api/client';
import { keys, useNotifications } from '../../src/api/hooks';
import type { AppNotification, NotificationType } from '../../src/api/types';
import { EmptyState, Screen, Text } from '../../src/components/ui';
import { useTheme } from '../../src/theme/ThemeContext';

const COPY: Record<NotificationType, { icon: keyof typeof Ionicons.glyphMap; text: string }> = {
  muscle: { icon: 'barbell', text: 'muscled your post' },
  follow: { icon: 'person-add', text: 'followed you' },
  follow_request: { icon: 'person-add-outline', text: 'requested to follow you' },
  follow_accepted: { icon: 'checkmark-circle', text: 'accepted your follow request' },
  comment: { icon: 'chatbubble', text: 'commented on your post' },
  reminder: { icon: 'alarm', text: 'Time to post your workout!' },
};

export default function Notifications() {
  const { colors, spacing } = useTheme();
  const { data } = useNotifications();
  const qc = useQueryClient();
  const markRead = useMutation({
    mutationFn: () => api.post('/notifications/read-all'),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.notifications }),
  });

  // Mark all read once when the list is opened with unread items.
  useEffect(() => {
    if (data?.some((n: AppNotification) => !n.is_read)) markRead.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [data]);

  return (
    <Screen>
      <View style={{ padding: spacing.lg, paddingBottom: spacing.sm }}>
        <Text variant="title">Alerts</Text>
      </View>
      <FlatList
        data={data ?? []}
        keyExtractor={(n) => String(n.id)}
        contentContainerStyle={{ padding: spacing.lg, paddingTop: 0, flexGrow: 1 }}
        renderItem={({ item }: { item: AppNotification }) => {
          const c = COPY[item.type];
          return (
            <View
              style={{
                flexDirection: 'row',
                alignItems: 'center',
                gap: spacing.md,
                paddingVertical: spacing.md,
                borderBottomWidth: 1,
                borderBottomColor: colors.border,
              }}
            >
              <Ionicons name={c.icon} size={22} color={colors.accent} />
              <Text style={{ flex: 1 }}>
                {item.actor_id ? <Text weight="700">Someone </Text> : null}
                {c.text}
              </Text>
              {!item.is_read ? (
                <View
                  style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: colors.accent }}
                />
              ) : null}
            </View>
          );
        }}
        ListEmptyComponent={
          <EmptyState icon="notifications-outline" title="No alerts yet" subtitle="Muscles, comments, and followers show up here." />
        }
      />
    </Screen>
  );
}
