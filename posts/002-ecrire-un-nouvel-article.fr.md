---
title: Comment rédiger, nommer et organiser un nouvel article
date: 2026-05-04
date_modified: 2026-12-24
excerpt: Apprenez à nommer et structurer un article Pureblog, à renseigner son titre et sa description, puis à ajouter ses traductions.
---

Ce tutoriel vous guidera sur la façon d'écrire un article sur votre Pureblog.

# Convention de nommage et dossiers

Par défaut, les articles de votre Pureblog se trouvent dans le dossier `posts/`.

Créez un nouveau fichier nommé `<id>-<slug>.<lang>.md`. Par exemple : `042-premier-article.fr.md`.

# Entête

Votre article se compose d'un entête qui sera utile au référencement et à la structure de votre site. Remplissez l'entête avec les lignes ci-dessous :

```
---
title: Mon premier article
date: 2026-05-07
---
```

# Date de publication

Par souci de simplicité, Pureblog utilise uniquement la date pour les articles. Vu que les flux RSS nécessitent également l'heure et le fuseau horaire, ces derniers sont configurés dans le fichier de configuration (section `publish`). Le fuseau horaire par défaut est `Europe/Brussels` (configurable via `publish.default_timezone`) et le passage à l'heure d'été est géré automatiquement.

Conservez la date de publication d’origine dans `date`. Lorsque vous apportez une modification importante à un article, ajoutez ou actualisez `date_modified` dans l’en-tête, par exemple `date_modified: 2026-05-20` (`AAAA-MM-JJ`). Avec ces dates de publication et de révision, Pureblog affiche `2026-05-07 (dernière mise à jour 2026-05-20)` sur la page de l’article. Définissez le libellé de chaque langue sous `languages.last_edition_labels` dans `config/config.yml`. Si `date_modified` est absent, seule la date de publication s’affiche.

# Description de l'article

Par défaut, les 200 premiers caractères de l'article sont utilisés comme description sur la page d'accueil, dans le flux RSS et dans les balises pour le référencement. Si vous désirez définir manuellement la description, vous pouvez la personnaliser avec le tag `excerpt` dans l'entête.

Par exemple :

```
---
title: Mon premier article
date: 2026-05-07
excerpt: Ceci est mon premier article sur Pureblog
---
```

# Contenu

Après l'entête, vous êtes libre d'écrire le contenu que vous voulez. La mise en page et les différentes typographies sont décrites dans la [page concernant le design](posts/004-design-mise-en-page-et-typographie.fr.md).

# Temps de lecture

Pureblog calcule automatiquement un temps de lecture estimé pour chaque article (à raison de 200 mots par minute, avec un minimum d'une minute). Ce temps est affiché à côté de la date, à la fois sur la page d'accueil et sur la page de l'article. Le libellé associé (par exemple « min de lecture » en français) est configuré pour chaque langue dans `languages.reading_time_labels` du fichier de configuration.

# Rédaction de l'article dans les autres langues

Vous pouvez maintenant rédiger votre article dans les autres langues en anglais et en néerlandais. La seule règle à respecter est que l'identifiant soit identique.

Donc, vous pouvez créer les articles `042-first-post.en.md` et `042-eerst-bericht.nl.md`. Ils seront automatiquement liés à votre premier article comme traductions.

Vous trouverez plus de [détails concernant la gestion multilingue sur la page dédiée](posts/005-gestion-multilingue.fr.md).
