/**
 * Small themed UI primitives shared across screens: Screen wrapper, Text,
 * Button, TextField, Card, and EmptyState. Keeping them here enforces
 * consistent spacing, color, and accessibility (labels, hit targets, dynamic
 * type via allowFontScaling default).
 */
import { Ionicons } from '@expo/vector-icons';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  Text as RNText,
  type TextProps,
  TextInput,
  type TextInputProps,
  View,
  type ViewProps,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useTheme } from '../theme/ThemeContext';

export function Screen({ children, scroll }: { children: React.ReactNode; scroll?: boolean }) {
  const { colors } = useTheme();
  const Body = scroll ? ScrollView : View;
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: colors.background }} edges={['top']}>
      <Body style={{ flex: 1 }} contentContainerStyle={scroll ? { padding: 16 } : undefined}>
        {children}
      </Body>
    </SafeAreaView>
  );
}

type TxtProps = TextProps & {
  variant?: 'title' | 'heading' | 'body' | 'caption';
  color?: string;
  weight?: '400' | '600' | '700' | '800';
};

export function Text({ variant = 'body', color, weight, style, ...rest }: TxtProps) {
  const { colors } = useTheme();
  const sizes = { title: 28, heading: 20, body: 16, caption: 13 } as const;
  return (
    <RNText
      style={[
        {
          color: color ?? colors.textPrimary,
          fontSize: sizes[variant],
          fontWeight: weight ?? (variant === 'title' || variant === 'heading' ? '800' : '400'),
        },
        style,
      ]}
      {...rest}
    />
  );
}

type ButtonProps = {
  title: string;
  onPress: () => void;
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  loading?: boolean;
  disabled?: boolean;
  icon?: keyof typeof Ionicons.glyphMap;
};

export function Button({
  title,
  onPress,
  variant = 'primary',
  loading,
  disabled,
  icon,
}: ButtonProps) {
  const { colors, radius } = useTheme();
  const bg = {
    primary: colors.accent,
    secondary: colors.surfaceAlt,
    danger: colors.danger,
    ghost: 'transparent',
  }[variant];
  const fg =
    variant === 'secondary' || variant === 'ghost' ? colors.textPrimary : colors.onAccent;
  const isDisabled = disabled || loading;

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={title}
      accessibilityState={{ disabled: isDisabled }}
      onPress={onPress}
      disabled={isDisabled}
      style={({ pressed }) => ({
        backgroundColor: bg,
        opacity: isDisabled ? 0.5 : pressed ? 0.85 : 1,
        paddingVertical: 14,
        paddingHorizontal: 20,
        borderRadius: radius.md,
        flexDirection: 'row',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 8,
        minHeight: 48,
        borderWidth: variant === 'ghost' ? 1 : 0,
        borderColor: colors.border,
      })}
    >
      {loading ? (
        <ActivityIndicator color={fg} />
      ) : (
        <>
          {icon ? <Ionicons name={icon} size={18} color={fg} /> : null}
          <RNText style={{ color: fg, fontWeight: '700', fontSize: 16 }}>{title}</RNText>
        </>
      )}
    </Pressable>
  );
}

export function TextField({ label, ...rest }: TextInputProps & { label?: string }) {
  const { colors, radius, spacing } = useTheme();
  return (
    <View style={{ gap: spacing.xs, marginBottom: spacing.md }}>
      {label ? (
        <Text variant="caption" color={colors.textSecondary} weight="600">
          {label}
        </Text>
      ) : null}
      <TextInput
        placeholderTextColor={colors.textSecondary}
        accessibilityLabel={label}
        style={{
          backgroundColor: colors.surface,
          color: colors.textPrimary,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.md,
          paddingHorizontal: 14,
          paddingVertical: 12,
          fontSize: 16,
          minHeight: 48,
        }}
        {...rest}
      />
    </View>
  );
}

export function Card({ children, style, ...rest }: ViewProps) {
  const { colors, radius } = useTheme();
  return (
    <View
      style={[
        {
          backgroundColor: colors.surface,
          borderRadius: radius.lg,
          borderWidth: 1,
          borderColor: colors.border,
          overflow: 'hidden',
        },
        style,
      ]}
      {...rest}
    >
      {children}
    </View>
  );
}

export function EmptyState({
  icon,
  title,
  subtitle,
}: {
  icon: keyof typeof Ionicons.glyphMap;
  title: string;
  subtitle?: string;
}) {
  const { colors, spacing } = useTheme();
  return (
    <View style={{ alignItems: 'center', padding: spacing.xxl, gap: spacing.sm }}>
      <Ionicons name={icon} size={48} color={colors.textSecondary} />
      <Text variant="heading" style={{ textAlign: 'center' }}>
        {title}
      </Text>
      {subtitle ? (
        <Text color={colors.textSecondary} style={{ textAlign: 'center' }}>
          {subtitle}
        </Text>
      ) : null}
    </View>
  );
}
