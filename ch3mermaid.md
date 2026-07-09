# Git基礎解説サンプル

このファイルは、`md2tex` のMermaid変換テストを兼ねたGitの解説ドキュメントです。

## Gitの3つのエリア

Gitはファイルを「ワーキングツリー」「ステージングエリア」「ローカルリポジトリ」の3つのエリアで管理します。

```mermaid
    graph LR
    A[Working Tree] -->|git add| B[Staging Area]
    B -->|git commit| C[Local Repository]
    C -->|git checkout| A

    style A fill:#f9f,stroke:#333,stroke-width:2px
    style B fill:#bbf,stroke:#333,stroke-width:2px
    style C fill:#bfb,stroke:#333,stroke-width:2px
```

## 基本的なブランチワークフロー

機能開発（Feature）を別ブランチで行い、メイン（Main）ブランチにマージする流れです。

```mermaid
gitGraph
    commit id: "Initial commit"
    branch feature
    checkout feature
    commit id: "Add new feature"
    commit id: "Fix bug in feature"
    checkout main
    merge feature
    commit id: "Release v1.0"
```

## リモートリポジトリとの連携

チーム開発における、ローカルとリモート（GitHubなど）の間でのコードのやり取りを表しています。

```mermaid
sequenceDiagram
    actor Developer as 開発者
    participant Local as ローカルPC
    participant Remote as GitHub (Remote)

    Developer->>Local: コードを編集
    Developer->>Local: git add & git commit
    Developer->>Remote: git push
    Note over Remote: リモートが更新される
    Developer->>Remote: git pull (別のPCから)
    Remote-->>Local: 最新のコードを反映
```


