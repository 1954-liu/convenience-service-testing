# 把项目代码推到 GitHub（逐步操作）

> 目标：把 `D:\张洪\convenience-service` 推到已有的仓库
> `https://github.com/1954-liu/convenience-service-testing`，让代码、提交历史和 3 个缺陷 issue 在同一个仓库里。
>
> 全程你手动操作，**不要把 GitHub 密码或 token 发给我**。

---

## 第 1 步：把仓库里的 README 删掉（让仓库变空）

你建仓库时勾了「Add a README file」，仓库里现在有一个自动生成的 README.md。
本地项目里也有 README.md，直接推会冲突。最简单的办法是先把网上的那个删掉：

1. 浏览器打开 <https://github.com/1954-liu/convenience-service-testing>
2. 点文件列表里的 **README.md**
3. 页面右上角点 **🗑 删除图标**（在铅笔图标旁边）→ 点 **Commit changes**（或 Delete file）
4. 现在仓库应该显示一个「Quick setup」页面（说明是空仓库了）

> 3 个 issue 不受影响——issue 和代码是分开存的。
> 删除后仓库文件虽然空了，但历史里还留着「创建 README」「删除 README」两条提交，
> 与本地历史无共同祖先，因此下文推送要用 `-f` 强制覆盖。

---

## 第 2 步：生成推送用的 Token（GitHub 不允许用账号密码推送）

> ⚠️ 注意：token 在**个人账号设置**里，不在仓库的 Settings 页面（仓库 Settings 里的 Deploy keys 是另一回事）。

1. 直接打开 <https://github.com/settings/tokens>，或者：点右上角头像 → **Settings** → 左侧最下 **Developer settings** → **Personal access tokens** → **Tokens (classic)**
2. 点 **Generate new token** → 选 **Generate new token (classic)**
3. 填写：
   - **Note**：`convenience-service push`
   - **Expiration**：7 days（够用，过期可再生成）
   - **Select scopes**：勾选 **`repo`**（整行勾上，包含私有仓库读写）
4. 拉到最下面点 **Generate token**
5. 复制生成的 `ghp_` 开头的字符串（**只显示这一次**，先粘到记事本）

---

## 第 3 步：本地推送（在项目目录的终端里执行）

打开 Windows 终端 / PowerShell，执行：

```bash
cd D:\张洪\convenience-service

git remote add origin https://github.com/1954-liu/convenience-service-testing.git
git branch -M main
git push -f -u origin main   # 远端还留着自动生成的 README 提交，需强制覆盖（只影响那两条无用提交）
```

推送时会提示输入账号密码：

| 提示 | 填什么 |
|---|---|
| `Username for 'https://github.com'` | `1954-liu` |
| `Password for 'https://1954-liu@github.com'` | **粘贴第 2 步的 token**（不是账号密码） |

> 粘贴时屏幕不显示任何字符，是正常的，粘完直接回车。

---

## 第 4 步：验证

1. 刷新 <https://github.com/1954-liu/convenience-service-testing>
   应该能看到 `app/`、`tests/`、`docs/`、`README.md` 等文件
2. 点 **Commits**（或地址加 `/commits/main`），应该看到 **二十多次提交**（每个实验阶段的提交都在），
   其中就有：
   - `45586a9` refactor(delivery): 服务工厂与评价服务下沉、缺陷修复与交付文档
   - `2056f38` test(integration): 模块接口集成测试与接口缺陷修复（BUG-03）
3. 回到 **Issues**，3 条缺陷仍然在

把仓库链接发我，我把报告里「缺陷管理」和「交付清单」的引用补上仓库地址。

---

## 常见报错对照

| 报错 | 原因 | 解决 |
|---|---|---|
| `Support for password authentication was removed` | 密码框里填了账号密码 | 改填 token |
| `Authentication failed` | 填错 token / token 过期 / 没勾 `repo` | 重新生成 token；或到「控制面板 → 凭据管理器 → Windows 凭据」删掉 `git:https://github.com` 那条再试 |
| `! [rejected] main -> main (fetch first)` / `refusing to merge unrelated histories` | 远端还留着旧提交（README 的创建/删除） | 用 `git push -f -u origin main` 覆盖；或回第 1 步把仓库彻底清空 |
| `src refspec main does not match any` | 本地分支名不是 main | 先执行 `git branch -M main` |
| `Failed to connect to github.com` / 超时 | 网络到 GitHub 不稳定 | 多试几次；或换个网络（手机热点）再推 |
| `remote: Permission to ... denied` | token 属于别的账号 / 无仓库权限 | 确认仓库地址里的用户是你（1954-liu） |

---

## 推完之后会变成什么样

- 一个仓库里同时有：**代码 + 完整提交历史 + 3 个缺陷 issue**
- issue 评论里写着 `本地仓库提交 45586a9`，老师点 **Commits** 就能对上号
- 10 份 Word 报告因为 `.gitignore` 排除了 `reports/**/*.docx`，**不会**上传（报告单独交）
