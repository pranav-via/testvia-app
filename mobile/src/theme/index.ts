// Theme configuration for the app

export const Colors = {
  light: {
    primary: '#007AFF',
    secondary: '#5856D6',
    accent: '#FF9500',
    success: '#34C759',
    error: '#FF3B30',
    warning: '#FFCC00',
    background: '#FFFFFF',
    surface: '#F2F2F7',
    text: '#000000',
    textSecondary: '#8E8E93',
    border: '#E5E5EA',
    editorBg: '#FFFFFF',
    editorText: '#000000',
    editorLine: '#E5E5EA',
  },
  dark: {
    primary: '#0A84FF',
    secondary: '#5E5CE6',
    accent: '#FF9F0A',
    success: '#30D158',
    error: '#FF453A',
    warning: '#FFD60A',
    background: '#000000',
    surface: '#1C1C1E',
    text: '#FFFFFF',
    textSecondary: '#8E8E93',
    border: '#38383A',
    editorBg: '#1E1E1E',
    editorText: '#D4D4D4',
    editorLine: '#2D2D2D',
  },
};

export const Spacing = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 32,
};

export const Typography = {
  title: {
    fontSize: 28,
    fontWeight: '700' as const,
  },
  heading: {
    fontSize: 20,
    fontWeight: '600' as const,
  },
  subheading: {
    fontSize: 17,
    fontWeight: '600' as const,
  },
  body: {
    fontSize: 17,
    fontWeight: '400' as const,
  },
  caption: {
    fontSize: 13,
    fontWeight: '400' as const,
  },
  small: {
    fontSize: 11,
    fontWeight: '400' as const,
  },
};

export const EditorTheme = {
  light: {
    background: '#FFFFFF',
    foreground: '#000000',
    line: '#E5E5EA',
    selection: '#007AFF33',
    keyword: '#C91F37',
    string: '#277714',
    number: '#1C3AA9',
    comment: '#8E8E93',
    function: '#6B2FBB',
    operator: '#000000',
  },
  dark: {
    background: '#1E1E1E',
    foreground: '#D4D4D4',
    line: '#2D2D2D',
    selection: '#0A84FF33',
    keyword: '#C586C0',
    string: '#CE9178',
    number: '#B5CEA8',
    comment: '#6A9955',
    function: '#DCDCAA',
    operator: '#D4D4D4',
  },
};