/**
 * TanStack Query hooks — the app's server-state layer (per the spec).
 *
 * Queries cache reads (feed, profiles, comments, notifications); mutations wrap
 * writes (muscle, comment, follow, block, hide, report) and invalidate the
 * relevant queries so the UI stays consistent without manual refetching.
 */
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from './client';
import type {
  AppNotification,
  Comment,
  FeedResponse,
  Post,
  Profile,
  UserSummary,
} from './types';

export const keys = {
  feed: ['feed'] as const,
  profile: (username: string) => ['profile', username] as const,
  userPosts: (username: string) => ['userPosts', username] as const,
  comments: (postId: number) => ['comments', postId] as const,
  notifications: ['notifications'] as const,
  nearby: ['discover', 'nearby'] as const,
  search: (q: string) => ['discover', 'search', q] as const,
};

// --- Queries ------------------------------------------------------------------
export function useFeed() {
  return useQuery({ queryKey: keys.feed, queryFn: () => api.get<FeedResponse>('/feed') });
}

export function useProfile(username: string) {
  return useQuery({
    queryKey: keys.profile(username),
    queryFn: () => api.get<Profile>(`/users/${username}`),
    enabled: Boolean(username),
  });
}

export function useUserPosts(username: string) {
  return useQuery({
    queryKey: keys.userPosts(username),
    queryFn: () => api.get<Post[]>(`/users/${username}/posts`),
    enabled: Boolean(username),
  });
}

export function useComments(postId: number) {
  return useQuery({
    queryKey: keys.comments(postId),
    queryFn: () => api.get<Comment[]>(`/posts/${postId}/comments`),
  });
}

export function useNotifications() {
  return useQuery({
    queryKey: keys.notifications,
    queryFn: () => api.get<AppNotification[]>('/notifications'),
  });
}

export function useNearby() {
  return useQuery({ queryKey: keys.nearby, queryFn: () => api.get<Post[]>('/discover/nearby') });
}

export function useSearch(q: string) {
  return useQuery({
    queryKey: keys.search(q),
    queryFn: () => api.get<UserSummary[]>('/discover/search', { q }),
    enabled: q.trim().length > 0,
  });
}

// --- Mutations ----------------------------------------------------------------
export function useToggleMuscle() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (postId: number) => api.post(`/posts/${postId}/muscle`),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.feed }),
  });
}

export function useAddComment(postId: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: string) => api.post<Comment>(`/posts/${postId}/comments`, { body }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: keys.comments(postId) });
      qc.invalidateQueries({ queryKey: keys.feed });
    },
  });
}

export function useHidePost() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (postId: number) => api.post(`/posts/${postId}/hide`),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.feed }),
  });
}

export function useFollow() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (userId: number) => api.post(`/users/${userId}/follow`),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.feed }),
  });
}

export function useBlock() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (userId: number) => api.post(`/users/${userId}/block`),
    onSuccess: () => qc.invalidateQueries(),
  });
}

export function useReport() {
  return useMutation({
    mutationFn: (input: { target_type: 'post' | 'profile'; target_id: number; reason: string }) =>
      api.post('/reports', input),
  });
}

export function useCreatePost() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (input: {
      image_key: string;
      thumb_key: string;
      source: 'natty' | 'not_natty';
      caption: string;
    }) => api.post<Post>('/posts', input),
    onSuccess: () => qc.invalidateQueries({ queryKey: keys.feed }),
  });
}
