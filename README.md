# KPM stable

[![Registry checks](https://github.com/kyrosystems/kpm-stable/actions/workflows/pipeline.yml/badge.svg)](https://github.com/kyrosystems/kpm-stable/actions/workflows/pipeline.yml)

The stable registry for [KyroOS](https://github.com/kyrosystems/KyroOS/tree/dev) stores versioned JSON manifests under `packages/NAME/VERSION/manifest.json`. Publishers host their executable or native module separately. The [index branch](https://github.com/kyrosystems/kpm-stable/tree/index) contains generated metadata only.

| File | Consumer |
|---|---|
| [packages.json](https://raw.githubusercontent.com/kyrosystems/kpm-stable/index/packages.json) | Tools and humans, every submitted version |
| [catalog.kpmidx](https://raw.githubusercontent.com/kyrosystems/kpm-stable/index/catalog.kpmidx) | KPM1 guest client, highest numeric stable version per name |
| [catalog.kpmidx.sha256](https://raw.githubusercontent.com/kyrosystems/kpm-stable/index/catalog.kpmidx.sha256) | Catalog integrity check |
| [manifests](https://github.com/kyrosystems/kpm-stable/tree/index/manifests) | Individual guest manifests for the ISO build |

## Install

Obtain the catalog SHA-256 through a trusted channel. Replace SHA256 below with its 64 lowercase hex characters. The live client accepts a maximum of 128 entries per catalog. Its TLS client is experimental. Prefer an offline snapshot or a local mirror until authenticated TLS is available.

```sh
kpm update https://raw.githubusercontent.com/kyrosystems/kpm-stable/index/catalog.kpmidx SHA256
kpm search kyro
kpm show kyro-script-demo
kpm install kyro-script-demo
kpm verify kyro-script-demo
kyro-script-demo demo
kpm remove kyro-script-demo
```

Use root for changes. Catalog refresh merges entries and does not remove older names. Live installs are volatile. A matching checksum cannot establish publisher identity by itself.

## Publish a version

1. Build a static KyroOS x86-64 ELF, executable script or native relocatable module. Test on a clean guest. [Porting guide](https://github.com/kyrosystems/KyroOS/blob/dev/docs_en/porting_applications.md).
2. Publish the exact file as a GitHub Release asset or use an immutable raw GitHub URL with a full commit SHA. Keep it below or equal to 8 MiB. Compute `sha256sum FILE`.
3. Copy the [working example](packages/kyro-script-demo/1.0.0/manifest.json) into a new version directory. Use a lowercase name with digits and hyphens, at most 48 characters, and a stable MAJOR.MINOR.PATCH version. Set `type` to `bin` or `module`. Supply a description, maintainer, download URL and SHA-256. A module runs inside the kernel and requires separate manual review.
4. Run the checks below with Python 3.10 or later. Open a PR against main. Never commit artifacts under packages. Keep published versions immutable and submit fixes as a new version.

```sh
python3 tools/test_registry.py
python3 tools/registry.py --verify-downloads
python3 tools/registry.py --check
(cd dist && sha256sum -c catalog.kpmidx.sha256)
```

The compiler checks all versions, URL restrictions, duplicate fields, digest format and guest limits. Network verification downloads into memory, checks length, format and digest, and never executes artifacts. Pull requests have read-only permissions. On main the publish job optionally checks known VirusTotal reports by digest when the key is configured. Unknown files receive a warning. No file is uploaded to VirusTotal. Successful publication appends a commit to index. A failed validation leaves the previous index available. Review every source and build independently.

## Dependencies

Add an optional JSON array such as `"depends": ["gunzip", "helper"]` to a new version. Every referenced package must exist in the registry. Use distinct stable names, omit the field for no dependencies and keep the comma-separated list within 191 ASCII bytes. The entire guest record must fit in 512 bytes. The compiler rejects missing names, self references, duplicates and cycles among the latest versions. Older five-field guest manifests keep their exact bytes.

The guest receives `depends=gunzip,helper` in the generated `.kpm` file. Clients with dependency support install missing packages first and check installed copies by hash. Names carry no version constraints. A previous client that only understands five fields rejects a catalog containing this extension. Distribute an updated KyroOS image and a trusted catalog pin before introducing the first dependency in production.

## Сборка с KyroOS

В корне kpm-stable выполни `python3 tools/registry.py --verify-downloads`. Затем из соседнего каталога KyroOS выполни `make all KPM_REPO=../kpm-stable/dist/manifests`. Это добавит в образ манифесты. Сами программы будут загружаться во время установки. Для теста без доступа к GitHub используй локальное зеркало и отдельно проверенный хеш манифеста. См. [руководство KPM](https://github.com/kyrosystems/KyroOS/blob/dev/docs_ru/kpm.md).

Для зависимостей добавь поле `"depends": ["gunzip", "helper"]` в новую версию JSON-манифеста. Включай только уникальные имена из каталога. Пустое поле опусти. Компилятор проверяет существование пакетов и циклы среди последних версий. Список через запятую ограничен 191 байтом, а весь манифест гостя — 512 байтами. Нужен клиент KyroOS с поддержкой зависимостей.

[MIT license](LICENSE)
