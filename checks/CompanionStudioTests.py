"""Portable projects, conflicts and recovery in a real, hidden Tk editor."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/Metadata"))
import companion_studio as studio
from companion_project import create, read_project


class ProjectTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=str(self.root / "settings")))
        self.path = create(self.root / "Первый спутник", "TempOne")
        self.file = self.path.parent / "character.json"

    def test_copy_is_not_a_new_character(self):
        first = read_project(self.path)
        self.assertEqual(first, read_project(create(self.root / "Копия", copy_from=self.path)))
        second = read_project(create(self.root / "Следующий", "TempTwo"))
        self.assertTrue(set(first["guids"].values()).isdisjoint(second["guids"].values()))
        with self.assertRaises(ValueError):
            create(self.path.parent, "TempThree")
        with self.assertRaises(ValueError):
            read_project(self.file)
        self.file.write_text(self.file.read_text(encoding="utf-8").replace("TempOne", "TempTwo"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "owner"):
            read_project(self.path)

    def test_interrupted_replace_and_external_change(self):
        src = studio.Source(self.path, self.file.name)
        updated = src.text.replace('"ru": "TempOne"', '"ru": "Дозор"') + "\n"
        replace = Path.replace

        def interrupt(stage, target):
            if target == self.file:
                raise OSError("simulated interruption")
            return replace(stage, target)

        with patch.object(Path, "replace", interrupt), self.assertRaisesRegex(OSError, "interruption"):
            src.save(updated)
        self.assertEqual(src.original, self.file.read_bytes())
        self.assertEqual(studio.Source(self.path, self.file.name).recover(), updated)
        self.file.write_bytes(src.original + b" ")
        with self.assertRaisesRegex(ValueError, "извне"):
            src.save(updated)
        self.assertEqual(self.file.read_bytes(), src.original + b" ")
        with self.assertRaisesRegex(ValueError, "вручную"):
            studio.Source(self.path, self.file.name).recover()

    def test_dialog_owner_and_references(self):
        doc = studio.ProjectDialog(self.path)
        original = read_project(self.path)["guids"]
        self.assertNotIn("CampCue", studio.dialog_editor.layout(doc.data)[2])
        self.assertEqual(["CampCue"], doc.uses("Rejoin"))
        with self.assertRaisesRegex(ValueError, "CampCue"):
            doc.change_nodes("Rejoin")
        doc.change_nodes("CampCue", dict(key="Beacon", kind="cue", locKey="Beacon", text=dict(ru="Маяк", en="Beacon")))
        doc.validate(doc.data, save=True)
        saved = read_project(self.path)["guids"]
        self.assertEqual({**original, "Beacon": saved["Beacon"]}, saved)
        doc.update(dict(doc.data["nodes"][-1], label="Фонарь"))
        doc.validate(doc.data, save=True)
        self.assertEqual(saved, read_project(self.path)["guids"])
        doc.registry.write_bytes(doc.original_ids + b" ")
        with self.assertRaisesRegex(ValueError, "извне"):
            doc.validate(doc.data, save=True)

    def test_routes_preview_and_source(self):
        root = studio.tk.Tk()
        root.withdraw()
        editor = studio.Studio(root)
        path = Path(__file__).resolve().parents[1] / "recipes/lantern/LanternWarden.companion.json"
        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)
        try:
            editor.load(path)
            root.update()
            editor.routes()
            win = next(w for w in root.winfo_children() if isinstance(w, studio.tk.Toplevel))
            win.withdraw()
            buttons = {w.cget("text"): w for w in descendants(win) if isinstance(w, studio.ttk.Button)}
            fields = [w for w in descendants(win) if isinstance(w, studio.ttk.Entry)]
            view = next(w for w in descendants(win) if isinstance(w, studio.tk.Text))
            self.assertEqual(json.loads(view.get("1.0", "end"))["mode"], "structure")
            fields[2].insert(0, "Personal Confess")
            buttons["Прогноз"].invoke()
            result = json.loads(view.get("1.0", "end"))
            self.assertEqual("Confess", result["firstStop"]["next"])
            buttons["К первой ошибке"].invoke()
            root.update()
            self.assertEqual(editor.source.path, path.parent / "dialogs/recruitment.dialog.json")
            self.assertEqual(editor.editor.index("insert"), str(result["firstStop"]["line"]) + ".0")
        finally:
            root.destroy()

    def test_window(self):
        root = studio.tk.Tk()
        root.withdraw()
        editor = studio.Studio(root)
        try:
            editor.load(self.path)
            root.update()
            hook = self.path.parent / "authored/CustomHooks.cs"
            marker = hook.read_bytes()
            doc = json.loads(editor.content())
            doc["identity"]["name"]["ru"] = "Мира"
            doc["future"] = [True, 27]
            editor.show(json.dumps(doc, ensure_ascii=False))
            with patch.object(studio.messagebox, "askyesnocancel", return_value=None):
                editor.close()
            self.assertTrue(root.winfo_exists())
            editor.checkpoint()
            with patch.object(studio.messagebox, "askyesno", return_value=True):
                editor.load(self.path)
                root.update()
            self.assertEqual(doc, json.loads(editor.content()))
            self.assertTrue(editor.save(), editor.status.get())
            editor.close()
            root = studio.tk.Tk()
            root.withdraw()
            editor = studio.Studio(root)
            editor.load(self.path)
            root.update()
            self.assertEqual(doc, json.loads(editor.content()))
            editor.show("{")
            self.assertFalse(editor.save())
            editor.revert()
            self.assertEqual(doc, json.loads(editor.content()))
            self.assertFalse(editor.source.draft.exists())
            self.assertEqual(marker, hook.read_bytes())
            self.assertEqual("TempOne", read_project(self.path)["owner"])
        finally:
            root.destroy()

    def test_switch_language_preserves_buffer_and_undo(self):
        root = studio.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = studio.Studio(root)
        app.load(self.path)
        root.update()
        self.assertEqual("#10171f", root["background"])
        self.assertEqual("Сохранить", app.save_button["text"])
        text = app.editor
        sample = '{"name": "Мира 7 \U0001F31F", "level": 3}'
        app.show(sample)
        text.edit_separator()
        text.insert("end", "\n")
        text.mark_set("insert", "1.4")
        text.tag_add("sel", "1.2", "1.6")
        app.checkpoint()
        draft = app.source.draft.read_bytes()
        file = self.file.read_bytes()
        app.ui.switch(root, "en")
        self.assertEqual("Save", app.save_button["text"])
        self.assertIn("Draft", app.status.get())
        self.assertEqual(sample + "\n", app.content())
        self.assertEqual("1.4", text.index("insert"))
        self.assertEqual("name", text.get("sel.first", "sel.last"))
        self.assertEqual("3", text.get(*text.tag_ranges("number")))
        self.assertIn("key", text.tag_names("1.4"))
        self.assertEqual(draft, app.source.draft.read_bytes())
        self.assertEqual(file, self.file.read_bytes())
        text.edit_undo()
        self.assertEqual(sample, app.content())
        second = studio.tk.Tk()
        second.withdraw()
        self.addCleanup(second.destroy)
        reopened = studio.Studio(second)
        self.assertEqual("Save", reopened.save_button["text"])
        with patch("ui_language.set_locale", side_effect=PermissionError("read-only")), \
                patch.object(studio.messagebox, "showerror") as error:
            reopened.ui.switch(second, "ru")
            self.assertEqual("en", reopened.ui.selected.get())
            error.assert_called_once()

    def test_new_project_invalid_id(self):
        root = studio.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = studio.Studio(root)
        with patch.object(studio.simpledialog, "askstring", return_value="bad/path"), \
                patch.object(studio.filedialog, "asksaveasfilename") as folder:
            app.new()
            folder.assert_not_called()
            self.assertIn("ID мода", app.status.get())
            app.ui.switch(root, "en")
            self.assertIn("mod ID", app.status.get())

    def test_dialogue_language_is_independent(self):
        root = studio.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        app = studio.Studio(root)
        child = studio.tk.Toplevel(root)
        child.withdraw()
        editor = studio.dialog_editor.Editor(child, studio.ProjectDialog(self.path))
        editor.select("CampCue")
        editor.alias.insert("end", " · Маяк")
        self.assertTrue(editor.apply())
        editor.texts["ru"].insert("end", " Изменение.")
        editor.ports["answers"][0].set("Missing")
        self.assertFalse(editor.apply())
        history = list(editor.doc.history)
        menu = editor.menu.winfo_children()[0]
        for language, title, caption in (("en", "Delete node", "Save"), ("ru", "Удалить узел", "Сохранить")):
            editor.ui.switch(child, language)
            self.assertEqual(caption, app.save_button["text"])
            self.assertEqual(title, menu.entrycget("end", "label"))
            self.assertEqual(history, editor.doc.history)
            self.assertEqual("CampCue", editor.key)
            self.assertEqual("ru", editor.lang.get())
            self.assertTrue(editor.texts["ru"].get("1.0", "end-1c").endswith("Изменение."))
            self.assertEqual("Missing", editor.ports["answers"][0].get())
            self.assertIn("BROKEN_REF", editor.status["text"])
            self.assertEqual(language == "ru", "Проверьте ссылку" in editor.status["text"])
            self.assertTrue(editor.pending())
            self.assertEqual(editor.doc.original, editor.doc.path.read_bytes())
            self.assertEqual(editor.doc.original_ids, editor.doc.registry.read_bytes())

    def test_translate_multiple_dialogs(self):
        root = studio.tk.Tk()
        root.withdraw()
        try:
            editor = studio.dialog_editor.Editor(root, studio.ProjectDialog(self.path))
            editor.select("CampCue")
            editor.lang.set("en")
            editor.texts["en"].delete("1.0", "end")
            editor.save()
            self.assertIn("MISSING_LOCALIZATION", editor.status["text"])
            editor.texts["en"].insert("1.0", "Light the beacon.")
            editor.alias.insert("end", "Лагерь")
            editor.save()
            editor.draw()
            self.assertTrue(any("Light the beacon" in editor.canvas.itemcget(i, "text")
                                for i in editor.canvas.find_withtag("node_CampCue")
                                if editor.canvas.type(i) == "text"))
            self.assertIn("Light the beacon.", editor.doc.path.read_text(encoding="utf-8"))
            editor.select("Greeting")
            self.assertEqual("Greeting", editor.key)
            with patch.object(studio.simpledialog, "askstring", return_value="Spark"):
                editor.add_node("flag")
            editor.select("Decline")
            with patch.object(studio.simpledialog, "askinteger", return_value=5):
                editor.change_rule("onSelect", dict(type="increment_flag", target="Spark"))
            editor.select("Join")
            editor.change_rule("showConditions", dict(type="flag_unlocked", target="Spark"))
            editor.change_rule("showConditions", "Or")
            editor.save()
            self.assertIn("Проверено", editor.status["text"])
            self.assertCountEqual(["Decline", "Join"], editor.doc.uses("Spark"))
            self.assertEqual("recruit_companion", editor.node["onSelect"][0]["type"])
            self.assertEqual("Or", editor.node["showConditions"]["operation"])
            editor.change_rule("showConditions", 0)
            self.assertEqual(["Decline"], editor.doc.uses("Spark"))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
