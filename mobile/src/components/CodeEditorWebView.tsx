import React, { useRef, useCallback, useEffect } from 'react';
import { View, StyleSheet, Platform } from 'react-native';
import { WebView, WebViewMessageEvent } from 'react-native-webview';
import { EditorSettings } from '../types';

interface CodeEditorWebViewProps {
  value: string;
  language: string;
  settings: EditorSettings;
  onChange: (value: string) => void;
  onReady?: () => void;
}

// HTML template with CodeMirror embedded
const getEditorHTML = (initialValue: string, language: string, theme: 'light' | 'dark', fontSize: number, tabSize: number, wordWrap: boolean): string => {
  const isDark = theme === 'dark';
  const bgColor = isDark ? '#1E1E1E' : '#FFFFFF';
  const textColor = isDark ? '#D4D4D4' : '#000000';
  
  return `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body, #editor { 
      width: 100%; 
      height: 100vh; 
      overflow: hidden;
      font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
    }
    .CodeMirror {
      height: 100% !important;
      font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
      font-size: ${fontSize}px;
    }
  </style>
</head>
<body>
  <textarea id="editor">${initialValue.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</textarea>
  
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/codemirror.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/javascript/javascript.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/python/python.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/xml/xml.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/css/css.min.js"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/mode/clike/clike.min.js"></script>
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/codemirror.min.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/theme/dracula.min.css">
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/codemirror/5.65.13/addon/hint/show-hint.min.css">
  
  <script>
    var editor = CodeMirror.fromTextArea(document.getElementById('editor'), {
      mode: getLanguageMode('${language}'),
      theme: '${isDark ? 'dracula' : 'default'}',
      lineNumbers: true,
      lineWrapping: ${wordWrap},
      tabSize: ${tabSize},
      indentWithTabs: false,
      autofocus: true,
      scrollbarStyle: 'native'
    });
    
    function getLanguageMode(lang) {
      const modeMap = {
        'javascript': 'javascript',
        'js': 'javascript',
        'python': 'python',
        'py': 'python',
        'typescript': 'text/typescript',
        'ts': 'text/typescript',
        'html': 'xml',
        'css': 'css',
        'json': { name: 'javascript', json: true }
      };
      return modeMap[lang.toLowerCase()] || 'javascript';
    }
    
    // Debounced change handler
    var timeout;
    editor.on('change', function() {
      clearTimeout(timeout);
      timeout = setTimeout(function() {
        var code = editor.getValue();
        window.ReactNativeWebView.postMessage(JSON.stringify({
          type: 'change',
          value: code
        }));
      }, 300);
    });
    
    // Notify ready
    window.ReactNativeWebView.postMessage(JSON.stringify({
      type: 'ready'
    }));
    
    // Handle messages from React Native
    document.addEventListener('message', function(e) {
      var data = JSON.parse(e.data);
      if (data.type === 'setValue') {
        editor.setValue(data.value);
      } else if (data.type === 'setTheme') {
        editor.setOption('theme', data.theme === 'dark' ? 'dracula' : 'default');
      } else if (data.type === 'setFontSize') {
        editor.getWrapperElement().style.fontSize = data.fontSize + 'px';
        editor.refresh();
      } else if (data.type === 'getValue') {
        window.ReactNativeWebView.postMessage(JSON.stringify({
          type: 'value',
          value: editor.getValue()
        }));
      }
    });
    
    // Refresh on focus to fix rendering issues
    editor.on('focus', function() {
      editor.refresh();
    });
  </script>
</body>
</html>
  `;
};

export const CodeEditorWebView: React.FC<CodeEditorWebViewProps> = ({
  value,
  language,
  settings,
  onChange,
  onReady,
}) => {
  const webViewRef = useRef<WebView>(null);
  const lastValue = useRef(value);
  
  // Inject initial HTML
  const injectedJavaScript = getEditorHTML(
    value,
    language,
    settings.theme,
    settings.fontSize,
    settings.tabSize,
    settings.wordWrap
  );
  
  // Handle messages from WebView
  const handleMessage = useCallback((event: WebViewMessageEvent) => {
    try {
      const data = JSON.parse(event.nativeEvent.data);
      
      switch (data.type) {
        case 'change':
          if (data.value !== lastValue.current) {
            lastValue.current = data.value;
            onChange(data.value);
          }
          break;
        case 'ready':
          onReady?.();
          break;
        case 'value':
          // Response to getValue request
          break;
      }
    } catch (error) {
      console.error('Failed to parse WebView message:', error);
    }
  }, [onChange, onReady]);
  
  // Update editor when settings change
  useEffect(() => {
    webViewRef.current?.postMessage(JSON.stringify({
      type: 'setTheme',
      theme: settings.theme,
    }));
  }, [settings.theme]);
  
  useEffect(() => {
    webViewRef.current?.postMessage(JSON.stringify({
      type: 'setFontSize',
      fontSize: settings.fontSize,
    }));
  }, [settings.fontSize]);
  
  // Update value when prop changes (external update)
  useEffect(() => {
    if (value !== lastValue.current) {
      lastValue.current = value;
      webViewRef.current?.postMessage(JSON.stringify({
        type: 'setValue',
        value,
      }));
    }
  }, [value]);
  
  return (
    <View style={styles.container}>
      <WebView
        ref={webViewRef}
        source={{ html: injectedJavaScript }}
        style={styles.webView}
        onMessage={handleMessage}
        javaScriptEnabled={true}
        domStorageEnabled={true}
        startInLoadingState={true}
        scalesPageToFit={false}
        bounces={false}
        scrollEnabled={true}
        overScrollMode="never"
        androidLayerType="hardware"
        originWhitelist={['*']}
        mixedContentMode="compatibility"
      />
    </View>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1E1E1E',
  },
  webView: {
    flex: 1,
    backgroundColor: 'transparent',
  },
});