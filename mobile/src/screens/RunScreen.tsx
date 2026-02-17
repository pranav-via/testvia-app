import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  ActivityIndicator,
  StatusBar,
} from 'react-native';
import { useRoute, useNavigation, RouteProp } from '@react-navigation/native';
import { StackNavigationProp } from '@react-navigation/native-stack';
import { Ionicons } from '@expo/vector-icons';
import { RootStackParamList, RunResult } from '../types';
import { runCode } from '../services/runner';
import { Colors, Spacing, Typography } from '../theme';

type RunScreenRoute = RouteProp<RootStackParamList, 'Run'>;
type RunScreenNavigation = StackNavigationProp<RootStackParamList, 'Run'>;

export function RunScreen(): React.JSX.Element {
  const route = useRoute<RunScreenRoute>();
  const navigation = useNavigation<RunScreenNavigation>();
  const { projectId, fileId, code, language } = route.params;

  const [result, setResult] = useState<RunResult | null>(null);
  const [running, setRunning] = useState(false);
  const [output, setOutput] = useState<string>('');

  useEffect(() => {
    // Auto-run when screen loads
    handleRun();
  }, []);

  const handleRun = async () => {
    setRunning(true);
    setResult(null);
    setOutput('');

    try {
      const runResult = await runCode(language, code);
      setResult(runResult);
      setOutput(runResult.output);
    } catch (error) {
      setResult({
        success: false,
        output: '',
        error: error instanceof Error ? error.message : 'Unknown error',
        executionTime: 0,
      });
      setOutput('Error: ' + (error instanceof Error ? error.message : 'Unknown error'));
    } finally {
      setRunning(false);
    }
  };

  const handleClear = () => {
    setResult(null);
    setOutput('');
  };

  const handleStop = () => {
    // For MVP, this just sets running to false
    // In a full implementation, we'd need to cancel the running code
    setRunning(false);
  };

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" />

      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          style={styles.headerButton}
          onPress={() => navigation.goBack()}
        >
          <Ionicons name="arrow-back" size={24} color="#FFFFFF" />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Run Output</Text>
        <View style={{ width: 40 }} />
      </View>

      {/* Language Badge */}
      <View style={styles.infoBar}>
        <View style={styles.languageBadge}>
          <Text style={styles.languageText}>{language.toUpperCase()}</Text>
        </View>
        {result && (
          <View style={styles.timeBadge}>
            <Ionicons name="time-outline" size={14} color="#8E8E93" />
            <Text style={styles.timeText}>{result.executionTime}ms</Text>
          </View>
        )}
      </View>

      {/* Output Area */}
      <ScrollView
        style={styles.outputContainer}
        contentContainerStyle={styles.outputContent}
      >
        {running ? (
          <View style={styles.runningContainer}>
            <ActivityIndicator size="large" color="#007AFF" />
            <Text style={styles.runningText}>Running code...</Text>
          </View>
        ) : !output ? (
          <View style={styles.emptyContainer}>
            <Ionicons name="terminal-outline" size={64} color="#8E8E93" />
            <Text style={styles.emptyText}>No output</Text>
            <Text style={styles.emptySubtext}>Press Run to execute your code</Text>
          </View>
        ) : (
          <>
            {result && !result.success && result.error && (
              <View style={styles.errorBanner}>
                <Ionicons name="alert-circle" size={16} color="#FF3B30" />
                <Text style={styles.errorBannerText}>Error occurred</Text>
              </View>
            )}
            <Text style={styles.outputText}>{output}</Text>
          </>
        )}
      </ScrollView>

      {/* Footer with Controls */}
      <View style={styles.footer}>
        <TouchableOpacity
          style={[styles.footerButton, styles.clearButton]}
          onPress={handleClear}
          disabled={running || !output}
        >
          <Ionicons name="trash-outline" size={20} color="#8E8E93" />
          <Text style={styles.footerButtonText}>Clear</Text>
        </TouchableOpacity>

        {running ? (
          <TouchableOpacity
            style={[styles.footerButton, styles.stopButton]}
            onPress={handleStop}
          >
            <Ionicons name="stop" size={20} color="#FFFFFF" />
            <Text style={styles.footerButtonText}>Stop</Text>
          </TouchableOpacity>
        ) : (
          <TouchableOpacity
            style={[styles.footerButton, styles.runButton]}
            onPress={handleRun}
          >
            <Ionicons name="play" size={20} color="#FFFFFF" />
            <Text style={styles.footerButtonText}>Run</Text>
          </TouchableOpacity>
        )}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1E1E1E',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#007AFF',
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    paddingTop: Spacing.lg,
  },
  headerButton: {
    padding: Spacing.sm,
  },
  headerTitle: {
    flex: 1,
    ...Typography.heading,
    color: '#FFFFFF',
    textAlign: 'center',
  },
  infoBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: Spacing.md,
    paddingVertical: Spacing.sm,
    backgroundColor: '#2D2D2D',
    borderBottomWidth: 1,
    borderBottomColor: '#38383A',
  },
  languageBadge: {
    backgroundColor: '#007AFF33',
    paddingHorizontal: Spacing.sm,
    paddingVertical: 4,
    borderRadius: 4,
  },
  languageText: {
    ...Typography.caption,
    color: '#007AFF',
    fontWeight: '600',
  },
  timeBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  timeText: {
    ...Typography.caption,
    color: '#8E8E93',
  },
  outputContainer: {
    flex: 1,
    backgroundColor: '#1E1E1E',
  },
  outputContent: {
    padding: Spacing.md,
    minHeight: '100%',
  },
  runningContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: Spacing.xl,
  },
  runningText: {
    ...Typography.body,
    color: '#8E8E93',
    marginTop: Spacing.md,
  },
  emptyContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    paddingVertical: Spacing.xl,
  },
  emptyText: {
    ...Typography.heading,
    color: '#8E8E93',
    marginTop: Spacing.lg,
  },
  emptySubtext: {
    ...Typography.body,
    color: '#6E6E73',
    marginTop: Spacing.sm,
    textAlign: 'center',
  },
  errorBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
    backgroundColor: '#FF3B301A',
    padding: Spacing.md,
    borderRadius: 8,
    marginBottom: Spacing.md,
  },
  errorBannerText: {
    ...Typography.caption,
    color: '#FF3B30',
    fontWeight: '600',
  },
  outputText: {
    ...Typography.caption,
    color: '#D4D4D4',
    fontFamily: 'Menlo, Monaco, "Courier New", monospace',
    lineHeight: 20,
  },
  footer: {
    flexDirection: 'row',
    padding: Spacing.md,
    gap: Spacing.md,
    backgroundColor: '#2D2D2D',
    borderTopWidth: 1,
    borderTopColor: '#38383A',
  },
  footerButton: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: Spacing.sm,
    paddingVertical: Spacing.md,
    borderRadius: 8,
  },
  clearButton: {
    backgroundColor: 'transparent',
    borderWidth: 1,
    borderColor: '#38383A',
  },
  stopButton: {
    backgroundColor: '#FF3B30',
  },
  runButton: {
    backgroundColor: '#007AFF',
  },
  footerButtonText: {
    ...Typography.subheading,
    fontWeight: '600',
  },
  [styles.clearButton.footerButtonText]: {
    color: '#8E8E93',
  },
  [styles.stopButton.footerButtonText]: {
    color: '#FFFFFF',
  },
  [styles.runButton.footerButtonText]: {
    color: '#FFFFFF',
  },
});