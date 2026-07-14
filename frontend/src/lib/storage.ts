/**
 * Token storage abstraction.
 *
 * On native (iOS/Android) refresh/access tokens live in the OS secure enclave
 * via expo-secure-store (Keychain/Keystore), as the spec requires. expo-secure-
 * store is unavailable on web, so there we fall back to AsyncStorage
 * (localStorage) purely so the web build runs during development.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const isWeb = Platform.OS === 'web';

export async function setItem(key: string, value: string): Promise<void> {
  if (isWeb) return AsyncStorage.setItem(key, value);
  return SecureStore.setItemAsync(key, value);
}

export async function getItem(key: string): Promise<string | null> {
  if (isWeb) return AsyncStorage.getItem(key);
  return SecureStore.getItemAsync(key);
}

export async function deleteItem(key: string): Promise<void> {
  if (isWeb) return AsyncStorage.removeItem(key);
  return SecureStore.deleteItemAsync(key);
}

export const TOKEN_KEYS = {
  access: 'postwrkt.accessToken',
  refresh: 'postwrkt.refreshToken',
} as const;
