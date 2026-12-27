## Стратегические события и проекты

В обеих играх BlueprintKingdomEvent и BlueprintKingdomProject наследуют BlueprintKingdomEventBase. В его исходнике проверка TriggerCondition вызывает Check(this) в KM и Check() в WOTR. HasLeaderAvailable и Solutions.CanSolve учитывают назначение советника и допустимость роли. В Solutions.Entries хранятся Leader, CanBeSolved и Resolutions. Пропущенные при сериализации значения оставляем неизвестными. SkipRoll и AutoResolveResult описывают вариант разрешения, а не факт выполнения.

### KM · CapitalCity

`2e22aa22543ef3844a10aefa2e4e0912`. KingdomSettlementCount считает занятые регионы с поселением не ниже Town, требуется минимум три. KingdomHasUpgradeableSettlement проверяет возможность улучшения Town в Shrike. ProjectStartBPCost равен 200 BP. При SkipRoll задан Success. В KingdomEvent.cs метод RunFinalResults проверяет соответствие мировоззрения, условия и MatchesMargin, запускает Actions и учитывает StatChanges. В Components[0] типа EventFinalResults для Results[0] первый вызов KingdomActionImproveSettlement с ToLevel City адресован Shrike. В KingdomActionImproveSettlement.cs ветвь SpecificRegion вызывает Settlement?.LevelUp(). Для обратного поиска регион имеет GUID `caacbcf9f6d6561459f526e584ded703`.

### WOTR · Aeon2FireElementals

`63364fac363349a99dd7fe96ca86dc7c`. TriggerCondition требует одновременно отсутствия эффекта KingdomBuffIsActive, открытого флага FlagUnlocked и отрицания KingdomProjectIsAvailable для самого указа без проверки ресурсов и лидера. В ProjectStartCost финансы и материалы равны 0, m_Favors равен 80. При SkipRoll задан Success. В Solutions.Entries[0] для Counselor ветвь Resolutions[2] добавляет эффект и вызывает CreateArmy. KingdomEvent.cs (строки 359–361) проверяет порог, мировоззрение и условие перед Actions.Run(). CreateArmy.cs (84–85) передаёт Location и Preset в CreateNewArmy. В BlueprintArmyPreset AeonFireElementals `cbb2c330c74144409e09a287105d6ed9` одно подразделение Squads[0] с Count 10. Включён m_ApplyRecruitIncrease, итоговое количество зависит от состояния кампании.

### Границы поиска

Для 12.1.6 достаточно условий, исходных затрат, вариантов решений, компонентов и подтверждённых ссылок внутри одной игры. Для WOTR отдельно раскрывается состав пресета. Совпадение имени роли не доказывает равенство механик. Чтобы проверить фактические расходы и эффекты, в изолированном профиле сравнить состояние до запуска, после списания и после завершения, записав роль, модификаторы и исход. Для KM сверить уровень поселения Shrike, для WOTR состав новой армии в указанной точке и активный эффект.

### Повторение через общий поиск

Из корня проекта после индексации обеих игр. Вместо GUID можно указать точное уникальное имя. strategy-in ищет подтверждённые ссылки из стратегических объектов на указанный объект игры.

```powershell
py -3.13 -B src/Metadata/discovery.py KM 2e22aa22543ef3844a10aefa2e4e0912 --source strategy
py -3.13 -B src/Metadata/discovery.py KM caacbcf9f6d6561459f526e584ded703 --source strategy-in
py -3.13 -B src/Metadata/discovery.py WOTR 63364fac363349a99dd7fe96ca86dc7c --source strategy
py -3.13 -B src/Metadata/discovery.py WOTR cbb2c330c74144409e09a287105d6ed9 --source strategy-in
py -3.13 -B src/Metadata/discovery.py WOTR cbb2c330c74144409e09a287105d6ed9 --source strategy
```

cost.status = unknown означает отсутствие явной цены старта. declared показывает только исходное значение. Внутри ресурсов учитывайте лишь присутствующие ключи. Варианты StatChanges и Actions сохраняют условия своих ветвей.
