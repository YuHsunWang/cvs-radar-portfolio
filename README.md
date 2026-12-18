# CVS Radar 超商雷達

> 站在超商貨架前，30 秒決定買哪一個。

[![CI](https://github.com/YuHsunWang/cvs-radar-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/YuHsunWang/cvs-radar-portfolio/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)

**[線上試用](https://cvs-radar.vercel.app/)**

超商新品好不好吃，答案散在 PTT CVS 板的心得文和推文裡。CVS Radar 把這些討論整理成一張排行榜：每個商品一張卡，一個分數，一句重點，點開就能看大家怎麼說，再回到原文查證。

線上版收錄約 4,000 項商品，整理自 PTT 心得文與 YouTuber 開箱，資料從 2024 年 6 月開始累積。7-11、全家、萊爾富、OK 都有。

> **關於這個 repo**：這是作品集用的程式碼版本。程式、測試、文件與線上版相同，但不含真實資料：`data/results.json` 和 `web/public/data.json` 是由內建的合成範例貼文算出來的，`data/labels/*.csv` 只留欄位名稱（`gold_smoke.csv` 是合成的評測樣本）。真實的標記快取、商品照片和每日更新排程放在另一個私有 repo。想看實際資料請到上面的線上試用。

## 產品樣貌

<p align="center">
  <img src="docs/screenshots/app-overview.png" width="920" alt="CVS Radar 電腦版首頁：搜尋、分類、品牌、日期與排序篩選，只看素食與隱藏無分數選項，兩欄商品卡" />
</p>

<p align="center">
  <img src="docs/screenshots/app-mobile.png" width="260" alt="手機版首頁：品牌與分類快捷列、商品卡、右下角的排序與篩選按鈕" />
  &nbsp;&nbsp;
  <img src="docs/screenshots/product-detail.png" width="520" alt="點開的商品卡：商品照片、最新心得日期與共識、逐篇整理的大家怎麼說、推薦點與踩雷點、營養標示與 PTT 原文連結" />
</p>

**找商品**

- 預設排序是「近期推薦」：評價好、而且最近有人討論的商品排前面。也可以切換「討論熱度」或依分數排序。
- 依分類（正餐、甜點、冰品、飲料、麵包、零食）、品牌、心得日期篩選。手機上方有一排快捷按鈕，不用打開篩選面板。
- 「只看素食」只列出包裝或成分表確認過的素食商品；沒確認過的商品不會被當成素食。
- 搜尋把「咖喱」和「咖哩」、「起士」和「起司」當成同一個詞，也不管空白、標點和符號（「let's cafe」找得到 LetsCafé）。在搜尋框打「素食」，會列出有素食標記的商品。
- 已套用的條件（含搜尋字）列成一行，最後有「清除全部」，一次清掉。
- 第一次進站會有一段導覽，介紹搜尋、篩選、分數和商品卡；之後點問號按鈕可以重看。
- 網址會記住目前的搜尋、篩選、排序和點開的商品，複製網址就能分享同一個畫面。

**看一個商品**

- 卡片收起時只顯示通路、價格、心得篇數、品名、一句重點和分數。
- 點開後看得到商品照片、每一篇心得的一句整理、推薦點與踩雷點，以及每篇 PTT 原文的連結。
- 八成以上的商品有照片，來源是超商官網或 PTT 心得文，每張都標出處。
- 有 YouTuber 開箱過的商品，多一塊「YouTuber 怎麼說」：頻道名、一句整理和跳到影片那一秒的連結。PTT 沒人寫過的商品也會上架，標「YouTuber 開箱」、不給分數。
- 有官網營養標示的商品可以展開營養表；7-11 與全家提供熱量，部分全家商品另有完整營養素。
- 支援暗色模式。

## 一篇心得怎麼變成分數

<p align="center">
  <img src="docs/workflow-overview.png" width="1100" alt="五階段流程：公開文章、商品整理、語意判讀、共識彙整、快速查證" />
</p>

1. **收集**：讀取 PTT CVS 板的商品文與留言。
2. **認商品**：辨識通路、品名與價格，把寫法不同但其實是同一個的商品合併。一篇文章講好幾個商品時，會拆開來算。
3. **讀意思**：每則留言判成正面、中立或負面，排除離題、純附和、在講別家的內容。作者心得改寫成一句可以對回原文的整理。
4. **算共識**：同一個人留言再多也只算一票；人數不夠就不給分。
5. **能查證**：卡片給快速結論，點開後每個說法都能連回原文。

## 評分怎麼算

一則留言不是一票。它先被判斷算不算數，再給一個權重，最後和同商品的其他意見一起收斂成分數。程式在 `cvs_radar/scoring/compute.py`，參數在 `config.yaml`。

**每則意見的權重**

```
weight = credibility(帳號) × role_weight(角色) × exp(−λ · 天數)
```

- 作者和留言者的角色權重都是 `1.0`。
- 時間衰減 `λ = 0`：舊心得不會因為舊就被打折。新鮮度只用在「近期推薦」排序（24 天半衰期），不影響分數本身。
- 帳號可信度 `credibility = max(0.1, 1 − suspicion)`。可疑分只看三個跟灌票有關的訊號：24 小時內對同品牌連發（0.45）、留言彼此高度雷同（0.40）、打分老是極端（0.15）。留言少於 5 則的帳號不評。
- 可疑分**只用來在內部降權，不對外標記任何帳號**。公開資料不含帳號欄位，寫入時由 `cvs_radar/store.py` 清除並驗證。

**一人一票**：同一帳號在同一商品下的所有發言，先加權平均成一個立場，再進商品層。否則一個人連噓五則就等於五個人。

**業配指控**：留言指控某篇是業配時，降權的是被指控那篇的作者。至少要兩個不同帳號指控才算數。

**樣本不夠就不給分**

```
fair01 = (prior_strength · μ₀ + Σ wᵢsᵢ) / (prior_strength + Σ wᵢ)     # μ₀ = 0.5, prior_strength = 1.0
n_eff  = (Σ wᵢ)² / Σ wᵢ²
```

`n_eff` 是有效樣本數：權重越集中在少數人身上，它就越小。`n_eff < 3` 就判為「資料不足」，前端不顯示綜合評分也不顯示正／中／負百分比——約四分之一的商品因此留白。另外，合格留言者少於 4 位時也不顯示分數。寧可留白，也不給一個只有三個人講過、看起來卻很精確的數字。

**共識標籤**：用加權平均 `μ` 和標準差 `σ` 分成四種——`σ ≥ 0.26` 是評價兩極；`μ ≥ 0.68` 且 `σ ≤ 0.25` 是一致好評；`μ ≤ 0.45` 且 `σ ≤ 0.25` 是一致負評；其他是褒貶不一。

細節見 [評分決策](docs/DECISIONS.md) 與 [標註規範](docs/labeling_guideline.md)。

## 用了 LLM，結果還是能重現

情緒、品名、心得整理、代表留言、分類這五層都由 LLM 判讀。每筆結果用「內容指紋」當 key，快取在 `data/labels/*.csv` 並進版控（這個公開版只留欄位）。

指紋包含模型當時看到的每一樣東西，以情緒層為例：

```
SHA-256( 文章 ID ｜ 推噓標籤 ｜ NFKC 正規化留言 ｜ 品牌 ｜ 商品名 ｜ 文章標題 ｜ prompt 版本 )
```

所以相同的輸入不會再呼叫模型，也一定算出相同的分數；改了 prompt，舊答案會自動失效。這也讓 CI 跑得動、成本可控。驗證一個改動時，做法是改動前後各跑一次完整管線、比對整份結果，而不是只看單元測試綠燈。

## 系統架構

<p align="center">
  <img src="docs/architecture-overview.png" width="1100" alt="系統架構：爬取、LLM 標記、評分、前端資料建置、靜態網站的批次管線" />
</p>

所有判讀和計算都在發佈前的批次管線做完，產出一份 `web/public/data.json`。網站是靜態頁面，搜尋和篩選都在瀏覽器裡完成，沒有後端。

| 層 | 技術 |
|---|---|
| 資料收集 | Python、Requests、Beautiful Soup |
| 語意標記 | LLM 五層判讀，以內容指紋快取於 `data/labels/*.csv` |
| 評分 | 規則式情緒、貝氏收斂、一人一票、帳號降權 |
| 前端 | Next.js 15、React 19、TypeScript、Tailwind CSS |
| 品質 | Pytest、Vitest、Ruff、TypeScript、Next.js production build |
| 部署 | Vercel 靜態匯出 |

## 在本地執行

需要 Python 3.12 以上和 Node.js 20。以下步驟都從 repo 根目錄開始。

**網站**

```bash
python -m pip install ".[core]"
cd web
npm ci
npm run build:data
npm run dev
```

開啟 `http://localhost:3000`，會看到由範例貼文算出的 4 項商品。

**資料管線（離線範例）**

```bash
python -m pip install -r requirements.txt
python run.py --demo
```

`--demo` 使用合成的範例貼文，不需要網路。實際爬取請遵守來源站台的速率限制與使用條款。`cvs_radar/api.py` 另有一個本地用的 FastAPI 查詢服務，公開網站不需要它。

## 驗證

與 CI 的檢查一致：

```bash
python -m pip install ".[core,api,dev]"
python -m pytest -q
ruff check .

cd web
npm ci
npm run build:data
git diff --exit-code -- public/data.json
npm test
npx tsc --noEmit
npm run build
```

後端四百多個測試（公開版略過 12 個需要真實標記資料的測試，見 `tests/conftest.py`）、前端一百多個測試，涵蓋解析邊界、商品合併、情緒歸屬、一人一票、分數校準、搜尋與篩選、分享網址與靜態匯出。

## 部署與資料更新

線上版在 <https://cvs-radar.vercel.app/>，由私有 repo 部署，這個 repo 沒有連到任何部署。

資料由一台排程主機每天執行：爬取、五層 LLM 標記、重算、建置公開資料，再 commit 回私有 repo 觸發部署。排程腳本和主機設定不在這個 repo 裡；`scripts/check_data_freshness.py` 是用來檢查資料有沒有過期的工具。

## 專案結構

```text
cvs_radar/              解析、情緒、評分、服務與報表
config.yaml             評分、情緒與爬蟲參數
crawl_job.py            PTT 爬取、儲存與重算入口
run.py                  離線範例與管線 CLI
scripts/                標記、稽核、官方營養資料等工具
  prompts/              各標記層的 LLM prompt
tests/                  後端與資料建置測試
web/
  components/           商品卡、篩選與詳情
  lib/                  搜尋、篩選、排序與分享網址邏輯
  build_data.py         把結果與標記快取轉成公開資料
  public/data.json      瀏覽器讀取的商品資料（此處為範例）
data/labels/            LLM 標記、人工覆寫、素食標示、商品照片清單（此處只有欄位）
docs/                   評分決策、管線、陷阱紀錄與截圖
```

## 限制

- 語意判讀還是可能誤讀反諷、迷因和省略主詞的比較句，所以保留人工覆寫和原文連結。
- 商品合併靠正規化後的名稱，罕見的命名變體仍可能拆開或誤合。
- 網站是預先算好的快照，不是即時資料。
- 新商品的照片要手動補上，所以新品一開始可能沒有照片。
- 素食標示只涵蓋人工確認過的少數商品；沒有標示不代表不是素食。

## 聲明

這是獨立的作品集專案，與 PTT 及任何超商品牌都沒有關聯。商品評價來自公開的使用者內容，應視為購買參考，而不是客觀的品質主張。
