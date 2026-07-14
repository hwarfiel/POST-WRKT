// Babel config for Expo (SDK 52). babel-preset-expo handles Expo Router and
// react-native-web transforms; the module-resolver mirrors the "@/*" tsconfig path.
module.exports = function (api) {
  api.cache(true);
  return {
    presets: ['babel-preset-expo'],
  };
};
