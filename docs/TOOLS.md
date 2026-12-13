[Главная](../README.md) · [Проверка среды](../stages/00-environment.md)

# Рабочее окружение

| Компонент | Проверено 13 декабря 2026 |
|---|---|
| .NET SDK | 8.0.319 и 10.0.405 обнаружены |
| Игры | Assembly-CSharp обеих игр, UMM WotR, оба MainMenu.cs и папка blueprints WotR найдены |
| Sculta 0.4.6 | Выполнен экспорт GLB. Рядом есть sculta-mcp.exe, подключение MCP не проверялось |
| Blender 5.3.1 из Steam | Фоновый импорт GLB и экспорт OBJ |
| Unity Hub | Зарегистрированы 2019.4.26f1 и 2020.3.48f1. Оба редактора выполнили C#-проверку модели |

## Повторить из корня в PowerShell 7

```powershell
./checks/Model.ps1
./checks/Unity.ps1
./checks/Progress.ps1
```

Первый сценарий ищет Sculta в `$HOME/sculta/target/release`, Blender в реестре. Для другой установки передайте пути к программам через параметры -Sculta и -Blender. Второй читает editors-v2.json из Unity Hub и использует два отдельных проекта в artifacts. Запускайте последовательно, при ошибке остановитесь и откройте check.log соответствующего редактора. Не храните свои ресурсы в этих проектах, проверка заменяет тестовые файлы и манифест пакетов.

Ожидается одна сетка и 144 треугольника. OBJ передаёт только тестовую геометрию без материалов. Совместимость с шаблоном Owlcat, игровыми шейдерами и AssetBundle проверяется на [этапе 06](../stages/06-assets.md).

Для WotR использовать переменные WOTR_PATH, WOTR_DECOMPILED, WOTR_BLUEPRINTS и WOTR_REFS. Для Kingmaker использовать соответствующие KM_PATH, KM_DECOMPILED, KM_BLUEPRINTS и KM_REFS. Не переносить игровые сборки или сохранения в Git.
