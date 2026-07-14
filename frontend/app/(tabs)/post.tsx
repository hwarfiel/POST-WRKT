/**
 * Post tab — the daily ritual.
 *
 * Two paths set the authenticity source:
 *   • Shoot live in-app (front/rear camera)  → NATTY
 *   • Upload from the library                → NOT-NATTY
 *
 * Posting is gated on a verified email (matching the backend), and the backend
 * enforces one post per local day, so a 409 is shown as "already posted today".
 * After choosing a photo the user adds an optional caption and confirms.
 */
import { CameraView, useCameraPermissions, type CameraType } from 'expo-camera';
import * as ImagePicker from 'expo-image-picker';
import { router } from 'expo-router';
import { useRef, useState } from 'react';
import { Alert, Image, Pressable, View } from 'react-native';

import { ApiError } from '../../src/api/client';
import { useCreatePost } from '../../src/api/hooks';
import type { PostSource } from '../../src/api/types';
import { NattyTag } from '../../src/components/NattyTag';
import { Button, EmptyState, Screen, Text, TextField } from '../../src/components/ui';
import { uploadPhoto } from '../../src/lib/upload';
import { useTheme } from '../../src/theme/ThemeContext';

export default function PostScreen() {
  const { colors, spacing, radius } = useTheme();
  const createPost = useCreatePost();

  const [source, setSource] = useState<PostSource | null>(null);
  const [uri, setUri] = useState<string | null>(null);
  const [caption, setCaption] = useState('');
  const [cameraOpen, setCameraOpen] = useState(false);
  const [facing, setFacing] = useState<CameraType>('back');
  const [permission, requestPermission] = useCameraPermissions();
  const [submitting, setSubmitting] = useState(false);
  const cameraRef = useRef<CameraView>(null);

  const reset = () => {
    setSource(null);
    setUri(null);
    setCaption('');
    setCameraOpen(false);
  };

  // Email verification is required before the first post. The backend is the
  // source of truth and returns 403 for unverified users, which onSubmit surfaces.

  const openCamera = async () => {
    if (!permission?.granted) {
      const res = await requestPermission();
      if (!res.granted) {
        Alert.alert('Camera needed', 'Enable camera access to shoot a NATTY photo.');
        return;
      }
    }
    setCameraOpen(true);
  };

  const capture = async () => {
    const photo = await cameraRef.current?.takePictureAsync({ quality: 0.7 });
    if (photo?.uri) {
      setUri(photo.uri);
      setSource('natty');
      setCameraOpen(false);
    }
  };

  const pickFromLibrary = async () => {
    const res = await ImagePicker.launchImageLibraryAsync({
      mediaTypes: ['images'],
      quality: 0.7,
      allowsEditing: true,
      aspect: [1, 1],
    });
    if (!res.canceled && res.assets[0]) {
      setUri(res.assets[0].uri);
      setSource('not_natty');
    }
  };

  const onSubmit = async () => {
    if (!uri || !source) return;
    setSubmitting(true);
    try {
      const { image_key, thumb_key } = await uploadPhoto(uri);
      await createPost.mutateAsync({ image_key, thumb_key, source, caption: caption.trim() });
      reset();
      Alert.alert('Posted!', 'Your workout is up. See you tomorrow. 💪');
      router.replace('/(tabs)/feed');
    } catch (e) {
      const msg =
        e instanceof ApiError
          ? e.status === 403
            ? 'Verify your email before your first post (check your inbox).'
            : e.message
          : 'Upload failed';
      Alert.alert('Could not post', msg);
    } finally {
      setSubmitting(false);
    }
  };

  if (cameraOpen) {
    return (
      <View style={{ flex: 1, backgroundColor: '#000' }}>
        <CameraView ref={cameraRef} style={{ flex: 1 }} facing={facing} />
        <View
          style={{
            position: 'absolute',
            bottom: 48,
            left: 0,
            right: 0,
            flexDirection: 'row',
            alignItems: 'center',
            justifyContent: 'space-around',
          }}
        >
          <Pressable accessibilityLabel="Cancel" onPress={() => setCameraOpen(false)}>
            <Text color="#fff" weight="700">Cancel</Text>
          </Pressable>
          <Pressable
            accessibilityLabel="Take photo"
            onPress={capture}
            style={{ width: 72, height: 72, borderRadius: 36, backgroundColor: '#fff' }}
          />
          <Pressable
            accessibilityLabel="Flip camera"
            onPress={() => setFacing((f) => (f === 'back' ? 'front' : 'back'))}
          >
            <Text color="#fff" weight="700">Flip</Text>
          </Pressable>
        </View>
      </View>
    );
  }

  return (
    <Screen scroll>
      <Text variant="title" style={{ marginBottom: spacing.md }}>
        Today&apos;s workout
      </Text>

      {uri ? (
        <View style={{ gap: spacing.md }}>
          <View>
            <Image
              source={{ uri }}
              style={{ width: '100%', aspectRatio: 1, borderRadius: radius.lg }}
            />
            <View style={{ position: 'absolute', top: spacing.md, right: spacing.md }}>
              {source ? <NattyTag source={source} /> : null}
            </View>
          </View>
          <TextField
            label="Caption (optional)"
            value={caption}
            onChangeText={setCaption}
            placeholder="Leg day 🦵"
            maxLength={500}
            multiline
          />
          <Button title="Post it" onPress={onSubmit} loading={submitting} icon="checkmark-circle" />
          <Button title="Choose a different photo" variant="ghost" onPress={reset} />
        </View>
      ) : (
        <View style={{ gap: spacing.lg }}>
          <EmptyState
            icon="camera-outline"
            title="One photo, once a day"
            subtitle="Shoot live for a NATTY tag, or upload for NOT-NATTY."
          />
          <Button title="Shoot live (NATTY)" onPress={openCamera} icon="flash" />
          <Button
            title="Upload from library (NOT-NATTY)"
            variant="secondary"
            onPress={pickFromLibrary}
            icon="cloud-upload"
          />
          <Text variant="caption" color={colors.textSecondary} style={{ textAlign: 'center' }}>
            The NATTY badge means the photo was shot in-app. It&apos;s a proxy for authenticity,
            not proof.
          </Text>
        </View>
      )}
    </Screen>
  );
}
