import tkinter as tk
from tkinter import ttk, messagebox
import datetime
import requests
from bs4 import BeautifulSoup

class RecipeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("食事メニュー提案アプリ")
        self.geometry("800x600")

        self._create_widgets()
        self._set_meal_time()

    def _set_meal_time(self):
        now = datetime.datetime.now().hour
        if 5 <= now < 10:
            meal_time = "朝食"
        elif 10 <= now < 15:
            meal_time = "昼食"
        elif 15 <= now < 22:
            meal_time = "夕食"
        else:
            meal_time = "間食"
        self.time_label.config(text=f"現在は {meal_time} です。")

    def _create_widgets(self):
        # --- 1. 時間帯 ---
        time_frame = ttk.LabelFrame(self, text="1. 時間帯")
        time_frame.pack(fill="x", padx=10, pady=5)
        self.time_label = ttk.Label(time_frame, text="現在は [時間帯] です。")
        self.time_label.pack(pady=5)

        # --- 2. 人数と気分 ---
        info_frame = ttk.LabelFrame(self, text="2. 基本情報")
        info_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(info_frame, text="人数:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.people_entry = ttk.Entry(info_frame)
        self.people_entry.grid(row=0, column=1, padx=5, pady=5, sticky="ew")

        ttk.Label(info_frame, text="今日の気分:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.mood_entry = ttk.Entry(info_frame)
        self.mood_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")

        info_frame.columnconfigure(1, weight=1)

        # --- 3. 冷蔵庫の食材 ---
        ingredients_frame = ttk.LabelFrame(self, text="3. 冷蔵庫にある主な食材（5つまで）")
        ingredients_frame.pack(fill="x", padx=10, pady=5)

        self.ingredient_entries = []
        for i in range(5):
            entry = ttk.Entry(ingredients_frame)
            entry.pack(fill="x", padx=5, pady=2)
            self.ingredient_entries.append(entry)

        # --- 4. レシピ提案 ---
        self.recipe_frame = ttk.LabelFrame(self, text="4. レシピ候補")
        self.recipe_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.recipe_var = tk.StringVar()
        ttk.Label(self.recipe_frame, text="ここにレシピ候補が表示されます。").pack()

        self.find_button = ttk.Button(self, text="レシピを探す", command=self._find_recipes)
        self.find_button.pack(pady=5)


        # --- 5. 買い物リスト ---
        shopping_list_frame = ttk.LabelFrame(self, text="5. 買い物リスト")
        shopping_list_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.shopping_list_text = tk.Text(shopping_list_frame, height=10)
        self.shopping_list_text.pack(fill="both", expand=True, padx=5, pady=5)

        self.create_list_button = ttk.Button(self, text="買い物リストを作成", command=self._create_shopping_list)
        self.create_list_button.pack(pady=5)

    def _find_recipes(self):
        # NOTE: この機能は楽天レシピのウェブサイト構造に依存しています。
        # ウェブサイトのHTML構造が変更されると、スクレイピングが機能しなくなる可能性があります。
        people = self.people_entry.get()
        if not people.isdigit() or int(people) <= 0:
            messagebox.showerror("入力エラー", "人数には1以上の整数を入力してください。")
            return

        mood = self.mood_entry.get()
        ingredients = [entry.get() for entry in self.ingredient_entries if entry.get()]

        if not mood and not ingredients:
            messagebox.showinfo("情報不足", "今日の気分または食材を入力してください。")
            return

        query = f"{mood} {' '.join(ingredients)}"
        url = f"https://recipe.rakuten.co.jp/search/{query}/?sv={people}"

        try:
            response = requests.get(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            for widget in self.recipe_frame.winfo_children():
                widget.destroy()

            recipe_items = soup.select(".recipe_item")[:3]
            if not recipe_items:
                ttk.Label(self.recipe_frame, text="レシピが見つかりませんでした。").pack()
                return

            self.recipes = []
            for item in recipe_items:
                title = item.select_one(".recipe_title").text.strip()
                recipe_url = item.select_one("a")["href"]
                self.recipes.append({"title": title, "url": recipe_url})
                ttk.Radiobutton(self.recipe_frame, text=title, value=recipe_url, variable=self.recipe_var).pack(anchor="w")

        except requests.exceptions.RequestException as e:
            messagebox.showerror("エラー", f"レシピの検索中にエラーが発生しました: {e}")

    def _create_shopping_list(self):
        # NOTE: この機能は楽天レシピのウェブサイト構造に依存しています。
        # ウェブサイトのHTML構造が変更されると、スクレイピングが機能しなくなる可能性があります。
        selected_recipe_url = self.recipe_var.get()
        if not selected_recipe_url:
            messagebox.showinfo("情報不足", "レシピを選択してください。")
            return

        try:
            response = requests.get(selected_recipe_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, "html.parser")

            recipe_ingredients = [item.text.strip() for item in soup.select(".recipe_material__item_name")]

            self.shopping_list_text.delete("1.0", tk.END)

            my_ingredients = [entry.get() for entry in self.ingredient_entries if entry.get()]

            # NOTE: 食材名の表記揺れ（例：「豚肉」「豚バラ肉」）には対応できないため、
            # ユーザーが入力した食材名が、レシピの材料名にそのまま含まれているかで判定する。
            # より高度な判定には、形態素解析などの自然言語処理が必要となる。
            shopping_list = [
                recipe_ing for recipe_ing in recipe_ingredients
                if not any(my_ing in recipe_ing for my_ing in my_ingredients if my_ing)
            ]

            if shopping_list:
                self.shopping_list_text.insert(tk.END, "\n".join(shopping_list))
            else:
                self.shopping_list_text.insert(tk.END, "追加で必要な食材はありません。")

        except requests.exceptions.RequestException as e:
            messagebox.showerror("エラー", f"買い物リストの作成中にエラーが発生しました: {e}")


if __name__ == "__main__":
    app = RecipeApp()
    app.mainloop()
