import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Alert,
  Modal,
  TextInput,
  ActivityIndicator,
  StatusBar,
} from 'react-native';
import { useRoute, useNavigation, RouteProp } from '@react-navigation/native';
import { StackNavigationProp } from '@react-navigation/native-stack';
import { Ionicons } from '@expo/vector-icons';
import { RootStackParamList, Project, FileRef, FileContent } from '../types';
import { CodeEditorWebView } from '../components/CodeEditorWebView';
import { getProject, readFile, writeFile, addFile, deleteFile, renameFile } from '../services/projectStore';
import { Colors, Spacing, Typography } from '../theme';

type EditorScreenRoute = RouteProp<RootStackParamList, 'Editor'>;
type EditorScreenNavigation = StackNavigationProp<RootStackParamList, 'Editor'>;

export function EditorScreen(): React.JSX.Element {
  const route = useRoute<EditorScreenRoute>();
  const navigation = useNavigation<EditorScreenNavigation>();
  const { projectId, fileId } = route.params;

  const [project, setProject] = useState<Project | null>(null);
  const [currentFile, setCurrentFile] = useState<FileRef | null>(null);
  const [code, setCode] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false);
  const [showFileMenu, setShowFileMenu] = useState(false);
  const [showNewFileModal, setShowNewFileModal] = useState(false);
  const [newFileName, setNewFileName] = useState('');
  const [editorReady, setEditorReady] = useState(false);

  // Editor settings (default, will be connected to Settings screen in future)
  const editorSettings = {
    fontSize: 14,
    theme: 'dark' as 'dark' | 'light',
    tabSize: 2,
    wordWrap: true,
  };

  // Load project and file
  useEffect(() => {
    loadProject();
  }, [projectId]);

  const loadProject = async () => {
    setLoading(true);
    try {
      const proj = await getProject(projectId);
      if (!proj) {
        Alert.alert('Error', 'Project not found');
        navigation.goBack();
        return;
      }
      setProject(proj);

      const fileToLoad = fileId 
        ? proj.files.find(f => f.id === fileId)
        : proj.files[0];
      
      if (fileToLoad) {
        setCurrentFile(fileToLoad);
        const content = await readFile(projectId, fileToLoad);
        setCode(content);
      }
    } catch (error) {
      Alert.alert('Error', 'Failed to load project');
    } finally {
      setLoading(false);
    }
  };

  // Auto-save with debounce
  useEffect(() => {
    if (!hasUnsavedChanges || !currentFile || !project) return;

    const timeoutId = setTimeout(async () => {
      await saveFile();
    }, 1000);

    return () => clearTimeout(timeoutId);
  }, [hasUnsavedChanges]);

  const saveFile = async () => {
    if (!currentFile || !project) return;

    setSaving(true);
    try {
      await writeFile(projectId, currentFile, code);
      setHasUnsavedChanges(false);
    } catch (error) {
      console.error('Failed to save file:', error);
    } finally {
      setSaving(false);
    }
  };

  const handleCodeChange = useCallback((newCode: string) => {
    setCode(newCode);
    setHasUnsavedChanges(true);
  }, []);

  const handleRun = () => {
    if (!currentFile) return;
    navigation.navigate('Run', {
      projectId,
      fileId: currentFile.id,
      code,
      language: currentFile.language,
    });
  };

  const handleCreateFile = async () => {
    if (!newFileName.trim()) {
      Alert.alert('Error', 'Please enter a file name');
      return;
    }

    // Determine language from extension
    const ext = newFileName.split('.').pop()?.toLowerCase() || '';
    const languageMap: Record<string, FileRef['language']> = {
      'js': 'javascript',
      'py': 'python',
      'ts': 'typescript',
      'html': 'html',
      'css': 'css',
      'json': 'json',
    };
    const language = languageMap[ext] || 'javascript';

    try {
      const newFile = await addFile(projectId, newFileName.trim(), language);
      setShowNewFileModal(false);
      setNewFileName('');
      setCurrentFile(newFile);
      setCode('');
    } catch (error) {
      Alert.alert('Error', 'Failed to create file');
    }
  };

  const handleDeleteFile = (file: FileRef) => {
    if (project?.files.length === 1) {
      Alert.alert('Error', 'Cannot delete the last file in a project');
      return;
    }

    Alert.alert(
      'Delete File',
      `Are you sure you want to delete "${file.title}"?`,
      [
        { text: 'Cancel', style: 'cancel' },
        {
          text: 'Delete',
          style: 'destructive',
          onPress: async () => {
            try {
              await deleteFile(projectId, file.id);
              // Reload project
              const updated = await getProject(projectId);
              if (updated) {
                setProject(updated);
                if (currentFile?.id === file.id) {
                  setCurrentFile(updated.files[0]);
                  const content = await readFile(projectId, updated.files[0]);
                  setCode(content);
                }
              }
            } catch (error) {
              Alert.alert('Error', 'Failed to delete file');
            }
          },
        },
      ]
    );
  };

  const handleSwitchFile = async (file: FileRef) => {
    if (hasUnsavedChanges) {
      Alert.alert(
        'Unsaved Changes',
        'You have unsaved changes. Save before switching?',
        [
          { text: 'Don\'t Save', onPress: () => switchToFile(file) },
          { text: 'Cancel', style: 'cancel' },
          {
            text: 'Save',
            onPress: async () => {
              await saveFile();
              switchToFile(file);
            },
          },
        ]
      );
    } else {
      switchToFile(file);
    }
  };

  const switchToFile = async (file: FileRef) => {
    setCurrentFile(file);
    setShowFileMenu(false);
    const content = await readFile(projectId, file);
    setCode(content);
  };

  if (loading || !project) {
    return (
      <View style={styles.centerContainer}>
        <ActivityIndicator size="large" color="#007AFF" />
      </View>
    );
  }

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

        <View style={styles.titleContainer}>
          <Text style={styles.projectName}>{project.name}</Text>
          <TouchableOpacity
            style={styles.fileButton}
            onPress={() => setShowFileMenu(true)}
          >
            <Text style={styles.fileName}>{currentFile?.title || 'No file'}</Text>
            <Ionicons name="chevron-down" size={16} color="#FFFFFF" />
          </TouchableOpacity>
        </View>

        <View style={styles.headerActions}>
          {hasUnsavedChanges && (
            <View style={styles.saveIndicator}>
              <Ionicons name="ellipse" size={8} color="#FFCC00" />
            </View>
          )}
          {saving && <ActivityIndicator size="small" color="#FFFFFF" />}
          <TouchableOpacity style={styles.headerButton} onPress={handleRun}>
            <Ionicons name="play" size={24} color="#FFFFFF" />
          </TouchableOpacity>
        </View>
      </View>

      {/* Editor */}
      {editorReady && currentFile ? (
        <CodeEditorWebView
          value={code}
          language={currentFile.language}
          settings={editorSettings}
          onChange={handleCodeChange}
          onReady={() => setEditorReady(true)}
        />
      ) : (
        <View style={styles.centerContainer}>
          <ActivityIndicator size="large" color="#007AFF" />
        </View>
      )}

      {/* File Menu Modal */}
      <Modal
        visible={showFileMenu}
        transparent
        animationType="fade"
        onRequestClose={() => setShowFileMenu(false)}
      >
        <TouchableOpacity
          style={styles.modalOverlay}
          activeOpacity={1}
          onPress={() => setShowFileMenu(false)}
        >
          <View style={styles.fileMenuContent}>
            <View style={styles.fileMenuHeader}>
              <Text style={styles.fileMenuTitle}>Files</Text>
              <TouchableOpacity
                style={styles.addFileButton}
                onPress={() => {
                  setShowFileMenu(false);
                  setShowNewFileModal(true);
                }}
              >
                <Ionicons name="add" size={20} color="#007AFF" />
              </TouchableOpacity>
            </View>
            {project.files.map((file) => (
              <TouchableOpacity
                key={file.id}
                style={[
                  styles.fileMenuItem,
                  currentFile?.id === file.id && styles.fileMenuItemActive,
                ]}
                onPress={() => handleSwitchFile(file)}
                onLongPress={() => handleDeleteFile(file)}
              >
                <Ionicons
                  name="document-text-outline"
                  size={20}
                  color={currentFile?.id === file.id ? '#007AFF' : '#8E8E93'}
                />
                <Text
                  style={[
                    styles.fileMenuItemText,
                    currentFile?.id === file.id && styles.fileMenuItemTextActive,
                  ]}
                >
                  {file.title}
                </Text>
                {file.id !== currentFile?.id && (
                  <TouchableOpacity
                    style={styles.deleteFileButton}
                    onPress={() => handleDeleteFile(file)}
                  >
                    <Ionicons name="close" size={16} color="#FF3B30" />
                  </TouchableOpacity>
                )}
              </TouchableOpacity>
            ))}
          </View>
        </TouchableOpacity>
      </Modal>

      {/* New File Modal */}
      <Modal
        visible={showNewFileModal}
        transparent
        animationType="fade"
        onRequestClose={() => setShowNewFileModal(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalContent}>
            <Text style={styles.modalTitle}>Create New File</Text>
            <TextInput
              style={styles.input}
              placeholder="filename.js"
              value={newFileName}
              onChangeText={setNewFileName}
              autoFocus
              onSubmitEditing={handleCreateFile}
            />
            <View style={styles.modalButtons}>
              <TouchableOpacity
                style={[styles.modalButton, styles.cancelButton]}
                onPress={() => setShowNewFileModal(false)}
              >
                <Text style={styles.cancelButtonText}>Cancel</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modalButton, styles.createButton]}
                onPress={handleCreateFile}
              >
                <Text style={styles.createButtonText}>Create</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1E1E1E',
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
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
  titleContainer: {
    flex: 1,
    marginLeft: Spacing.sm,
  },
  projectName: {
    ...Typography.small,
    color: '#FFFFFF80',
    marginBottom: 2,
  },
  fileButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
  },
  fileName: {
    ...Typography.body,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  headerActions: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: Spacing.sm,
  },
  saveIndicator: {
    width: 8,
    height: 8,
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  fileMenuContent: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    width: '80%',
    maxWidth: 400,
    maxHeight: '80%',
    overflow: 'hidden',
  },
  fileMenuHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: Spacing.lg,
    borderBottomWidth: 1,
    borderBottomColor: Colors.light.border,
  },
  fileMenuTitle: {
    ...Typography.heading,
    color: Colors.light.text,
  },
  addFileButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: '#F2F2F7',
    justifyContent: 'center',
    alignItems: 'center',
  },
  fileMenuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    padding: Spacing.md,
    gap: Spacing.sm,
    borderBottomWidth: 1,
    borderBottomColor: Colors.light.border,
  },
  fileMenuItemActive: {
    backgroundColor: '#F0F9FF',
  },
  fileMenuItemText: {
    flex: 1,
    ...Typography.body,
    color: Colors.light.text,
  },
  fileMenuItemTextActive: {
    color: '#007AFF',
    fontWeight: '600',
  },
  deleteFileButton: {
    padding: Spacing.xs,
  },
  modalContent: {
    backgroundColor: '#FFFFFF',
    borderRadius: 16,
    padding: Spacing.xl,
    width: '100%',
    maxWidth: 400,
  },
  modalTitle: {
    ...Typography.heading,
    color: Colors.light.text,
    marginBottom: Spacing.lg,
  },
  input: {
    borderWidth: 1,
    borderColor: Colors.light.border,
    borderRadius: 8,
    padding: Spacing.md,
    ...Typography.body,
    marginBottom: Spacing.lg,
  },
  modalButtons: {
    flexDirection: 'row',
    justifyContent: 'flex-end',
    gap: Spacing.md,
  },
  modalButton: {
    paddingHorizontal: Spacing.lg,
    paddingVertical: Spacing.sm,
    borderRadius: 8,
    minWidth: 80,
  },
  cancelButton: {
    backgroundColor: 'transparent',
  },
  createButton: {
    backgroundColor: '#007AFF',
  },
  cancelButtonText: {
    ...Typography.body,
    color: '#007AFF',
    fontWeight: '600',
  },
  createButtonText: {
    ...Typography.body,
    color: '#FFFFFF',
    fontWeight: '600',
  },
});