# Внешность Миры

## Портрет

Исходник [Mira.png](Mira.png) создан для демонстрации штатным инструментом imagegen 29.12.2026. Игровые ассеты в нём не использованы. Из каталога Toolkit запустить для нового каталога назначения

```powershell
./checks/PackPortrait.ps1 -Image recipes/lantern/art/Mira.png -Destination recipes/lantern/portraits -Center 0.48
```

В мод входят только три PNG из `portraits`. Исходная иллюстрация нужна для повторной подготовки портретов. Для другой композиции задайте центр по горизонтали, верхнюю границу и высоты портретов долями исходного размера через `-Center`, `-Top`, `-Head` и `-Bust`.

## Запрос на генерацию

Create an original hand-painted fantasy RPG companion portrait, tall full-bleed 2:3 illustration. Mira, the lantern keeper, is a human woman in her early thirties with a clear angular warm olive face, watchful grey-green eyes, thick dark brows, a short twist of raven-brown hair escaping a simple weathered steel cap, and a quiet, slightly crooked smile. She wears practical slate blue and brown studded leather over mail, a plain steel shoulder guard, narrow ochre scarf, leather gloves and travel boots. She is carrying an amber hexagonal brass signal lantern with a three-rayed cutout in her left hand held close to her chest. A longbow and a few white fletched arrows rise past her other shoulder. Show a single standing character nearly full length from cap to boots in a dark ruined stone watchroom. Cool blue daylight through an arched doorway in the distance, drifting dust, warm golden lantern light grazing her expressive face and worn armor, clean readable silhouette. The face is unobscured, eyes turned towards the viewer. Center the face horizontally in the upper fifth, leave a little space above the cap so the top portion works as a tight character icon. Traditional oil brushwork, rich shadows, natural anatomy and grounded proportions. No text, no frame, no insignia or signature, no UI, no other characters.

## Альтернативная модель всего персонажа

[make_models.py](make_models.py) строит авторские исходники демонстрации из геометрии Blender. Страж в доспехах имеет 18 подвижных костей. В обычном проекте Миры используется накидка с четырьмя костями. Вариант со стражем заменяет видимое тело и сохраняет игровой контроллер движений, лук и тот же экземпляр спутника. Две сборки Миры с одинаковым ID одновременно ставить нельзя.

Из корня Toolkit запустите следующий пример в PowerShell 7. Каждый вызов создаёт новый каталог. На ПК с несколькими версиями Blender укажите нужную через `PFKIT_BLENDER`. Перед сборкой закройте другие пакетные задачи Unity.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$cli = 'src/Metadata/companion_project.py'
$src = 'recipes/lantern/LanternWarden.companion.json'
$root = "$PWD/artifacts/author/skin-$([guid]::NewGuid().ToString('N'))"
$blender = py -3.13 -B -X utf8 -c "import sys; sys.path.insert(0,'src/Metadata'); import companion_assets; print(companion_assets.blender())"
& $blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python recipes/lantern/art/make_models.py -- "$root/models"
$m = py -3.13 -B -X utf8 $cli "$root/project" --copy $src
Copy-Item -LiteralPath "$root/models/Sentry.fbx" -Destination "$root/project/art/models/Sentry.fbx"
$file = "$root/project/art/models.json"
$art = Get-Content $file -Raw | ConvertFrom-Json -AsHashtable
$skin = $art.models.Mantle
$art.models.Remove('Mantle')
$skin.source = 'art/models/Sentry.fbx'
foreach ($entry in $art.models.Waylight.materials.GetEnumerator()) {
    $skin.materials[$entry.Key] = $entry.Value
}
$art.models.Sentry = $skin
$art.wear[0] = @{ model='Sentry'; socket='skin'; replace=$true }
$art.wear[1].sheathed.offset = @(0,0,-0.02)
$art | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $file -Encoding utf8
py -3.13 -X utf8 -B $cli $m --check | Out-Null
$build = py -3.13 -X utf8 -B $cli $m --build "$root/packages" | ConvertFrom-Json
$build | Select-Object owner, version, archive, sha256
```

Проверьте на изолированной копии с активной Мирой в пещере. Для `checks/CompanionWalk.ps1` передайте `-Manifest $m -Package $build.folder -SaveId $slot -ExpectedInstance $instance -Step walk`. Для других областей задайте проходимую точку `-Target @(X,Y,Z)`. Сверяйте снимки спереди, сбоку, со спины и в шаге. При `replace` исходная сетка остаётся в `hiddenRigs` как эталон для привязки. Если части тела расходятся, сравните `rest`, `live` и веса на суставе. Выравнивайте крепление оружия отдельно для новой толщины одежды. Для нескольких неподвижных участков жёсткой брони достаточно одного веса на вершину. Мягкая ткань требует плавных переходов.
