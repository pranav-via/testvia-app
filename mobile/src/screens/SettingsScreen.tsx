import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Switch,
  ScrollView,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { EditorSettings } from '../types';
import { Colors, Spacing, Typography } from '../theme';

const SETTINGS_KEY = '@codelearn_settings';

export function SettingsScreen(): React.JSX.Element {
  const [settings, setSettings] = useState<EditorSettings>({
    fontSize: 14,
    theme: 'dark',
    tabSize: 2,
    wordWrap: true,
  });

  useEffect(() => {
    loadSettings();
  }, []);

  const loadSettings = async () => {
    try {
      const data = await AsyncStorage.getItem(SETTINGS_KEY);
      if (data) {
        setSettings(JSON.parse(data));
      }
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const saveSettings = async (newSettings: EditorSettings) => {
    try {
      await AsyncStorage.setItem(SETTINGS_KEY, JSON.stringify(newSettings));
      setSettings(newSettings);
    } catch (error) {
      console.error('Failed to save settings:', error);
    }
  };

  const handleThemeToggle = () => {
    saveSettings({
      ...settings,
      theme: settings.theme === 'dark' ? 'light' : 'dark',
    });
  };

  const handleFontSizeChange = (delta: number) => {
    const newSize = Math.max(10, Math.min(24, settings.fontSize + delta));
    saveSettings({
      ...settings,
      fontSize: newSize,
    });
  };

  const handleTabSizeChange = () => {
    saveSettings({
      ...settings,
      tabSize: settings.tabSize === 2 ? 4 : 2,
    });
  };

  const handleWordWrapToggle = () => {
    saveSettings({
      ...settings,
      wordWrap: !settings.wordWrap,
    });
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Settings</Text>
      </View>

      {/* Theme Section */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Appearance</Text>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="moon-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel}>Dark Theme</Text>
              <Text style={styles.settingDescription}>Use dark color scheme</Text>
            </View>
          </View>
          <Switch
            value={settings.theme === 'dark'}
            onValueChange={handleThemeToggle}
            trackColor={{ false: '#E5E5EA', true: '#007AFF' }}
            thumbColor="#FFFFFF"
          />
        </View>
      </View>

      {/* Editor Section */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Editor</Text>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="text-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel}>Font Size</Text>
              <Text style={styles.settingDescription}>Editor text size</Text>
            </View>
          </View>
          <View style={styles.valueControl}>
            <TouchableOpacity
              style={styles.valueButton}
              onPress={() => handleFontSizeChange(-1)}
            >
              <Ionicons name="remove" size={20} color="#007AFF" />
            </TouchableOpacity>
            <Text style={styles.valueText}>{settings.fontSize}</Text>
            <TouchableOpacity
              style={styles.valueButton}
              onPress={() => handleFontSizeChange(1)}
            >
              <Ionicons name="add" size={20} color="#007AFF" />
            </TouchableOpacity>
          </View>
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="arrow-forward-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel}>Tab Size</Text>
              <Text style={styles.settingDescription}>Spaces per tab</Text>
            </View>
          </View>
          <View style={styles.valueControl}>
            <TouchableOpacity
              style={styles.valueButton}
              onPress={handleTabSizeChange}
            >
              <Text style={styles.valueButtonText}>{settings.tabSize}</Text>
            </TouchableOpacity>
          </View>
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="return-down-back-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel}>Word Wrap</Text>
              <Text style={styles.settingDescription}>Wrap long lines</Text>
            </View>
          </View>
          <Switch
            value={settings.wordWrap}
            onValueChange={handleWordWrapToggle}
            trackColor={{ false: '#E5E5EA', true: '#007AFF' }}
            thumbColor="#FFFFFF"
          />
        </View>
      </View>

      {/* About Section */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>About</Text>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="information-circle-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel}>CodeLearn</Text>
              <Text style={styles.settingDescription}>Version 1.0.0</Text>
            </View>
          </View>
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingInfo}>
            <Ionicons name="code-outline" size={24} color="#8E8E93" />
            <View style={styles.settingText}>
              <Text style={styles.settingLabel">Supported Languages</Text>
              <Text style={styles.settingDescription}>JavaScript (on-device)</Text>
            </View>
          </View>
        </View>
      </View>

      {/* Info */}
      <View style={styles.infoSection}>
        <Text style={styles.infoText}>
          A mobile coding learning app with built-in JavaScript execution.
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.light.background,
  },
  header: {
    padding: Spacing.lg,
    backgroundColor: '#FFFFFF',
    borderBottomWidth: 1,
    borderBottomColor: Colors.light.border,
  },
  headerTitle: {
    ...Typography.title,
    color: Colors.light.text,
  },
  section: {
    marginTop: Spacing.md,
    backgroundColor: '#FFFFFF',
    borderTopWidth: 1,
    borderBottomWidth: 1,
    borderColor: Colors.light.border,
  },
  sectionTitle: {
    ...Typography.caption,
    color: '#8E8E93',
    fontWeight: '600',
    textTransform: 'uppercase',
    paddingHorizontal: Spacing.lg,
    paddingTop: Spacing.md,
    paddingBottom: Spacing.sm,
  },
  settingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: Spacing.lg,
    paddingVertical: Spacing.md,
    borderBottomWidth: StyleSheet.hairlineWidth,
    borderBottomColor: Colors.light.border,
  },
  settingInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    flex: 1,
  },
  settingText: {
    marginLeft: Spacing.md,
    flex: 1,
  },
  settingLabel: {
    ...Typography.body,
    color: Colors.light.text,
    marginBottom: 2,
  },
  settingDescription: {
    ...Typography.caption,
    color: Colors.light.textSecondary,
  },
  valueControl: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  valueButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#F2F2F7',
    justifyContent: 'center',
    alignItems: 'center',
  },
  valueText: {
    ...Typography.body,
    fontWeight: '600',
    color: Colors.light.text,
    minWidth: 24,
    textAlign: 'center',
  },
  valueButtonText: {
    ...Typography.body,
    fontWeight: '600',
    color: '#007AFF',
    paddingHorizontal: Spacing.sm,
  },
  infoSection: {
    padding: Spacing.xl,
    marginTop: Spacing.md,
  },
  infoText: {
    ...Typography.caption,
    color: Colors.light.textSecondary,
    textAlign: 'center',
    lineHeight: 18,
  },
});