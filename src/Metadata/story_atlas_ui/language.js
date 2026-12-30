/* Translate Atlas controls only. Never look up arbitrary strings from games or saves. */
window.AtlasLanguage = (() => {
  "use strict";
  const root = document.documentElement;
  const tr = (ru, en) => root.lang === "en" ? en : ru;
  const labels = [];
  for (const [key, attribute] of [["en", null], ["enTitle", "title"], ["enLabel", "aria-label"], ["enHint", "placeholder"]]) {
    const selector = key.replace(/[A-Z]/g, (letter) => "-" + letter.toLowerCase());
    for (const element of document.querySelectorAll("[data-" + selector + "]")) {
      const ru = attribute ? element.getAttribute(attribute) : element.textContent;
      labels.push(() => {
        const value = tr(ru, element.dataset[key]);
        if (attribute) element.setAttribute(attribute, value);
        else element.textContent = value;
      });
    }
  }
  function apply(locale) {
    root.lang = locale;
    for (const label of labels) label();
  }

  // save.js also serves standalone reports and exposes these messages as plain strings.
  const saveErrors = new Map([
    ["Повреждённое сохранение или неизвестный формат.", "The save is damaged or has an unknown format."],
    ["Сохранение другой игры. Откройте соответствующее досье.", "This save is from another game. Switch games and try again."],
    ["Неподдерживаемая версия сохранения.", "Unsupported save version."],
    ["Не найден главный герой.", "The main character is missing."],
    ["У копий разные игры, кампании или версии.", "The saves have different games, campaigns or versions."],
    ["Ожидается файл .zks до 256 МБ.", "Choose a .zks file up to 256 MB."],
    ["Хеш копии не совпадает с именем.", "The save hash does not match its filename."],
    ["Повреждённый архив или неподдерживаемая структура сохранения.", "The archive is damaged or the save structure is unsupported."],
  ]);
  const saveError = (message) => tr(message, saveErrors.get(message) || message);
  return { tr, apply, saveError };
})();
