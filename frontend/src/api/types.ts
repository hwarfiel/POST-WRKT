/**
 * TypeScript mirrors of the backend's Pydantic response schemas
 * (see backend/app/schemas.py). Keeping these in sync is the API contract.
 */

export type TokenPair = {
  access_token: string;
  refresh_token: string;
  token_type: string;
};

export type PostSource = 'natty' | 'not_natty';
export type ModerationStatus = 'pending' | 'approved' | 'rejected' | 'removed';

export type Post = {
  id: number;
  user_id: number;
  username: string;
  image_url: string;
  thumb_url: string;
  caption: string;
  source: PostSource;
  moderation_status: ModerationStatus;
  created_at: string;
  muscle_count: number;
  comment_count: number;
  muscled_by_me: boolean;
};

export type Profile = {
  id: number;
  username: string;
  display_name: string;
  bio: string;
  avatar_url: string | null;
  is_private: boolean;
  workout_schedule: string | null;
  days_worked_out: number;
  streak: number;
};

export type Comment = {
  id: number;
  user_id: number;
  username: string;
  body: string;
  created_at: string;
};

export type FeedResponse = {
  posts: Post[];
  suggestions: { id: number; username: string; display_name: string }[];
};

export type UserSummary = { id: number; username: string; display_name: string };

export type NotificationType =
  | 'muscle'
  | 'follow'
  | 'follow_request'
  | 'follow_accepted'
  | 'comment'
  | 'reminder';

export type AppNotification = {
  id: number;
  type: NotificationType;
  actor_id: number | null;
  post_id: number | null;
  is_read: boolean;
  created_at: string;
};
