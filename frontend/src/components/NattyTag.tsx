/**
 * The NATTY / NOT-NATTY badge — the app's signature element.
 *
 * NATTY (green) = photo shot live in-app; NOT-NATTY (red) = uploaded from the
 * library. Color is always paired with text + an icon so the meaning is clear to
 * colorblind and screen-reader users (the badge exposes an accessibilityLabel).
 * The badge is a proxy for authenticity, not proof — see the onboarding note.
 */
import { Ionicons } from '@expo/vector-icons';
import { View } from 'react-native';

import { useTheme } from '../theme/ThemeContext';
import type { PostSource } from '../api/types';
import { Text } from './ui';

export function NattyTag({ source }: { source: PostSource }) {
  const { colors, radius } = useTheme();
  const isNatty = source === 'natty';
  const color = isNatty ? colors.natty : colors.notNatty;
  const label = isNatty ? 'NATTY' : 'NOT-NATTY';
  const icon = isNatty ? 'flash' : 'cloud-upload';

  return (
    <View
      accessibilityRole="text"
      accessibilityLabel={
        isNatty ? 'NATTY — shot live in-app' : 'NOT-NATTY — uploaded from library'
      }
      style={{
        flexDirection: 'row',
        alignItems: 'center',
        gap: 4,
        paddingHorizontal: 8,
        paddingVertical: 4,
        borderRadius: radius.pill,
        borderWidth: 1.5,
        borderColor: color,
        backgroundColor: `${color}22`,
      }}
    >
      <Ionicons name={icon} size={12} color={color} />
      <Text variant="caption" color={color} weight="800">
        {label}
      </Text>
    </View>
  );
}
