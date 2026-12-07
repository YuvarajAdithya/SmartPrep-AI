import { useEffect, useRef } from "react";
import {
  editor,
  languages,
  KeyCode,
  KeyMod,
} from "monaco-editor/editor/editor.api.js";
import "monaco-editor/languages/definitions/python/register.js";
import "monaco-editor/languages/definitions/cpp/register.js";
import "monaco-editor/languages/definitions/java/register.js";
import "monaco-editor/editor/contrib/suggest/browser/suggestController.js";
import "monaco-editor/editor/contrib/linesOperations/browser/linesOperations.js";
import EditorWorker from "monaco-editor/editor/editor.worker.js?worker";

globalThis.MonacoEnvironment = { getWorker: () => new EditorWorker() };

const words: Record<string, string[]> = {
  python: [
    "for",
    "in",
    "if",
    "else",
    "elif",
    "return",
    "range",
    "enumerate",
    "len",
    "set",
  ],
  cpp: [
    "for",
    "auto",
    "const",
    "int",
    "if",
    "else",
    "return",
    "std",
    "vector",
    "size",
  ],
  java: [
    "for",
    "int",
    "if",
    "else",
    "return",
    "class",
    "boolean",
    "length",
    "HashSet",
  ],
};

export default function MonacoDraft({
  code,
  language,
  onChange,
  onSave,
}: {
  code: string;
  language: string;
  onChange: (text: string) => void;
  onSave: () => void;
}) {
  const host = useRef<HTMLDivElement>(null);
  const instance = useRef<editor.IStandaloneCodeEditor | null>(null);
  const callbacks = useRef({ onChange, onSave, code });
  callbacks.current = { onChange, onSave, code };

  useEffect(() => {
    if (!host.current) return;
    const model = editor.createModel(callbacks.current.code, language);
    model.updateOptions({ tabSize: 4, insertSpaces: true });
    const view = editor.create(host.current, {
      model,
      ariaLabel: "Code editor",
      automaticLayout: true,
      minimap: { enabled: false },
      wordWrap: "on",
      scrollBeyondLastLine: false,
      links: false,
      glyphMargin: false,
      accessibilitySupport: "auto",
      detectIndentation: false,
    });
    instance.current = view;
    const change = model.onDidChangeContent(() => {
      if (model.getValue() !== callbacks.current.code)
        callbacks.current.onChange(model.getValue());
    });
    const completion = languages.registerCompletionItemProvider(language, {
      provideCompletionItems(currentModel, position) {
        if (currentModel !== model) return { suggestions: [] };
        const word = currentModel.getWordUntilPosition(position);
        return {
          suggestions: (words[language] ?? []).map((label) => ({
            label,
            kind: languages.CompletionItemKind.Keyword,
            insertText: label,
            range: {
              startLineNumber: position.lineNumber,
              endLineNumber: position.lineNumber,
              startColumn: word.startColumn,
              endColumn: word.endColumn,
            },
          })),
        };
      },
    });
    view.addCommand(KeyMod.CtrlCmd | KeyCode.KeyS, () =>
      callbacks.current.onSave(),
    );
    const scheme = matchMedia("(prefers-color-scheme: dark)");
    const applyTheme = () => {
      const selected = document.documentElement.dataset.theme;
      editor.setTheme(
        selected === "dark" || (selected !== "light" && scheme.matches)
          ? "vs-dark"
          : "vs",
      );
    };
    applyTheme();
    const observer = new MutationObserver(applyTheme);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    scheme.addEventListener("change", applyTheme);
    return () => {
      observer.disconnect();
      scheme.removeEventListener("change", applyTheme);
      completion.dispose();
      change.dispose();
      view.dispose();
      model.dispose();
      instance.current = null;
    };
  }, [language]);

  useEffect(() => {
    const model = instance.current?.getModel();
    if (model && model.getValue() !== code) model.setValue(code);
  }, [code]);

  function indent(direction: "indentLines" | "outdentLines") {
    const view = instance.current;
    view?.focus();
    void view?.getAction("editor.action." + direction)?.run();
  }

  return (
    <>
      <div className="workspace-actions">
        <button type="button" onClick={() => indent("indentLines")}>
          Indent selection
        </button>
        <button type="button" onClick={() => indent("outdentLines")}>
          Outdent selection
        </button>
      </div>
      <div className="monaco-draft" ref={host} />
      <p className="editor-hint">
        Ctrl+Space for suggestions. Ctrl+S or Cmd+S to save. Ctrl+M toggles Tab
        navigation.
      </p>
    </>
  );
}
