import tkinter as tk
from tkinter import ttk, messagebox
import re
from datetime import datetime
from database import Database


# ── Color palette ─────────────────────────────────────────────────────────────
C = {
    "primary":   "#2c3e50",
    "secondary": "#34495e",
    "accent":    "#2980b9",
    "success":   "#27ae60",
    "danger":    "#e74c3c",
    "warning":   "#f39c12",
    "light":     "#ecf0f1",
    "white":     "#ffffff",
    "text":      "#2c3e50",
    "muted":     "#95a5a6",
}

F_TITLE   = ("Segoe UI", 18, "bold")
F_HEADING = ("Segoe UI", 11, "bold")
F_BODY    = ("Segoe UI", 10)
F_SMALL   = ("Segoe UI", 9)

FIELDS = [
    ("First Name",   "first_name",   "e.g. John"),
    ("Last Name",    "last_name",    "e.g. Doe"),
    ("Birth Date",   "birth_date",   "DD/MM/YYYY"),
    ("Birth Place",  "birth_place",  "e.g. Algiers"),
    ("Phone Number", "phone_number", "e.g. 0550123456"),
]


class UserManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("User Management System")
        self.root.geometry("1150x670")
        self.root.minsize(900, 560)
        self.root.configure(bg=C["light"])

        self.db = None
        self.selected_id = None
        self.entries = {}
        self.placeholders = {}

        self._connect_db()
        if self.db is None:
            return

        self._setup_styles()
        self._build_ui()
        self.load_users()

    # ── Database connection ───────────────────────────────────────────────────

    def _connect_db(self):
        try:
            self.db = Database()
        except ConnectionError as e:
            messagebox.showerror("Database Connection Error", str(e))
            self.root.after(100, self.root.destroy)

    # ── Styles ────────────────────────────────────────────────────────────────

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview",
                        background=C["white"],
                        fieldbackground=C["white"],
                        foreground=C["text"],
                        font=F_BODY,
                        rowheight=28)
        style.configure("Treeview.Heading",
                        background=C["primary"],
                        foreground=C["white"],
                        font=F_HEADING,
                        relief="flat")
        style.map("Treeview.Heading",
                  background=[("active", C["secondary"])])
        style.map("Treeview",
                  background=[("selected", C["accent"])],
                  foreground=[("selected", C["white"])])

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg=C["primary"], height=62)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        tk.Label(header,
                 text="  \U0001F464  User Management System",
                 font=F_TITLE,
                 bg=C["primary"],
                 fg=C["white"]).pack(side=tk.LEFT, padx=16, pady=12)

        # Main area
        main = tk.Frame(self.root, bg=C["light"])
        main.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        self._build_form(main)
        self._build_table(main)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        tk.Label(self.root,
                 textvariable=self.status_var,
                 bd=1, relief=tk.SUNKEN, anchor=tk.W,
                 bg=C["secondary"], fg=C["white"],
                 font=F_SMALL, padx=10).pack(side=tk.BOTTOM, fill=tk.X)

    def _build_form(self, parent):
        frame = tk.LabelFrame(parent,
                              text="  User Details  ",
                              font=F_HEADING,
                              bg=C["light"], fg=C["primary"],
                              bd=2, relief=tk.GROOVE,
                              padx=14, pady=12)
        frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        for i, (label, key, placeholder) in enumerate(FIELDS):
            tk.Label(frame,
                     text=label,
                     bg=C["light"], fg=C["text"],
                     font=F_BODY, anchor=tk.W
                     ).grid(row=i * 2, column=0, columnspan=2,
                            sticky=tk.W, pady=(10, 0))
            entry = tk.Entry(frame,
                             font=F_BODY, width=28,
                             relief=tk.SOLID, bd=1,
                             fg=C["muted"])
            entry.insert(0, placeholder)
            entry.grid(row=i * 2 + 1, column=0, columnspan=2,
                       pady=(2, 0), sticky=tk.EW)
            self.entries[key] = entry
            self.placeholders[key] = placeholder
            self._bind_placeholder(entry, placeholder)

        # Buttons
        btn_frame = tk.Frame(frame, bg=C["light"])
        btn_frame.grid(row=len(FIELDS) * 2 + 1, column=0,
                       columnspan=2, pady=(20, 4))

        buttons = [
            ("Add User", C["success"], self.add_user,    "add_btn"),
            ("Update",   C["accent"],  self.update_user, "update_btn"),
            ("Clear",    C["muted"],   self.clear_form,  None),
            ("Delete",   C["danger"],  self.delete_user, "delete_btn"),
        ]
        for idx, (text, color, cmd, attr) in enumerate(buttons):
            btn = tk.Button(btn_frame,
                            text=text,
                            bg=color, fg=C["white"],
                            font=F_BODY,
                            width=11, height=1,
                            relief=tk.FLAT, cursor="hand2",
                            activebackground=color,
                            activeforeground=C["white"],
                            command=cmd)
            btn.grid(row=idx // 2, column=idx % 2, padx=5, pady=5)
            if attr:
                setattr(self, attr, btn)

        self.update_btn.config(state=tk.DISABLED)
        self.delete_btn.config(state=tk.DISABLED)

    def _build_table(self, parent):
        frame = tk.LabelFrame(parent,
                              text="  Users List  ",
                              font=F_HEADING,
                              bg=C["light"], fg=C["primary"],
                              bd=2, relief=tk.GROOVE,
                              padx=10, pady=10)
        frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Search bar row
        search_row = tk.Frame(frame, bg=C["light"])
        search_row.pack(fill=tk.X, pady=(0, 8))

        tk.Label(search_row, text="Search:",
                 bg=C["light"], fg=C["text"],
                 font=F_BODY).pack(side=tk.LEFT)

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._on_search())
        tk.Entry(search_row,
                 textvariable=self.search_var,
                 font=F_BODY, width=32,
                 relief=tk.SOLID, bd=1
                 ).pack(side=tk.LEFT, padx=(6, 0))

        self.count_var = tk.StringVar(value="0 users")
        tk.Label(search_row, textvariable=self.count_var,
                 bg=C["light"], fg=C["muted"],
                 font=F_SMALL).pack(side=tk.RIGHT, padx=8)

        tk.Button(search_row,
                  text="Refresh",
                  bg=C["secondary"], fg=C["white"],
                  font=F_SMALL, relief=tk.FLAT, cursor="hand2",
                  command=self.load_users
                  ).pack(side=tk.RIGHT)

        # Treeview + scrollbars
        cols = ("first_name", "last_name", "birth_date", "birth_place", "phone_number")
        headers = ("First Name", "Last Name", "Birth Date", "Birth Place", "Phone Number")
        widths  = (140, 140, 110, 150, 140)

        container = tk.Frame(frame, bg=C["light"])
        container.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(container, columns=cols,
                                 show="headings", selectmode="browse")
        for col, hdr, w in zip(cols, headers, widths):
            self.tree.heading(col, text=hdr,
                              command=lambda c=col: self._sort_column(c, False))
            self.tree.column(col, width=w, anchor=tk.CENTER)

        self.tree.tag_configure("odd",  background="#f5f5f5")
        self.tree.tag_configure("even", background=C["white"])

        vsb = ttk.Scrollbar(container, orient=tk.VERTICAL,   command=self.tree.yview)
        hsb = ttk.Scrollbar(container, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    # ── Placeholder helpers ───────────────────────────────────────────────────

    def _bind_placeholder(self, entry, placeholder):
        def on_focus_in(_e):
            if entry.get() == placeholder:
                entry.delete(0, tk.END)
                entry.config(fg=C["text"])

        def on_focus_out(_e):
            if not entry.get():
                entry.insert(0, placeholder)
                entry.config(fg=C["muted"])

        entry.bind("<FocusIn>",  on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)

    def _get_field(self, key):
        val = self.entries[key].get().strip()
        return "" if val == self.placeholders[key] else val

    # ── Validation ────────────────────────────────────────────────────────────

    def _validate(self):
        data = {key: self._get_field(key) for _lbl, key, _ph in FIELDS}

        for label, key, _ in FIELDS:
            if not data[key]:
                messagebox.showerror("Validation Error",
                                     f"'{label}' cannot be empty.")
                self.entries[key].focus_set()
                return None

        try:
            datetime.strptime(data["birth_date"], "%d/%m/%Y")
        except ValueError:
            messagebox.showerror("Validation Error",
                                 "Birth Date must be in DD/MM/YYYY format.\n"
                                 "Example: 25/03/1995")
            self.entries["birth_date"].focus_set()
            return None

        if not re.fullmatch(r"[+]?[0-9][\d\s\-]{6,14}", data["phone_number"]):
            messagebox.showerror("Validation Error",
                                 "Phone Number must be 7–15 digits "
                                 "(optionally starting with '+').\n"
                                 "Example: 0550123456")
            self.entries["phone_number"].focus_set()
            return None

        return data

    # ── CRUD operations ───────────────────────────────────────────────────────

    def add_user(self):
        data = self._validate()
        if data is None:
            return
        try:
            self.db.add_user(data)
            self.load_users()
            self.clear_form()
            self.status_var.set("User added successfully.")
            messagebox.showinfo("Success", "User added successfully!")
        except ValueError as e:
            messagebox.showerror("Duplicate Phone Number", str(e))
        except ConnectionError as e:
            messagebox.showerror("Database Unreachable", str(e))
            self.status_var.set("Database connection lost.")
        except Exception as e:
            messagebox.showerror("Unexpected Error", str(e))

    def update_user(self):
        if not self.selected_id:
            return
        data = self._validate()
        if data is None:
            return
        try:
            ok = self.db.update_user(self.selected_id, data)
            if ok:
                self.load_users()
                self.clear_form()
                self.status_var.set("User updated successfully.")
                messagebox.showinfo("Success", "User updated successfully!")
            else:
                messagebox.showwarning("No Change", "No changes were saved.")
        except ValueError as e:
            messagebox.showerror("Duplicate Phone Number", str(e))
        except ConnectionError as e:
            messagebox.showerror("Database Unreachable", str(e))
            self.status_var.set("Database connection lost.")
        except Exception as e:
            messagebox.showerror("Unexpected Error", str(e))

    def delete_user(self):
        if not self.selected_id:
            return
        vals = self.tree.item(self.selected_id)["values"]
        full_name = f"{vals[0]} {vals[1]}"
        if messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to delete '{full_name}'?\n"
            "This action cannot be undone."
        ):
            try:
                ok = self.db.delete_user(self.selected_id)
                if ok:
                    self.load_users()
                    self.clear_form()
                    self.status_var.set(f"User '{full_name}' deleted.")
                    messagebox.showinfo("Deleted", "User deleted successfully.")
                else:
                    messagebox.showerror("Error", "User not found in database.")
            except ConnectionError as e:
                messagebox.showerror("Database Unreachable", str(e))
                self.status_var.set("Database connection lost.")
            except Exception as e:
                messagebox.showerror("Unexpected Error", str(e))

    # ── Table helpers ─────────────────────────────────────────────────────────

    def load_users(self, users=None):
        for row in self.tree.get_children():
            self.tree.delete(row)
        try:
            if users is None:
                users = self.db.get_all_users()
        except ConnectionError as e:
            messagebox.showerror("Database Unreachable", str(e))
            self.status_var.set("Database connection lost.")
            self.count_var.set("? users")
            return
        for i, user in enumerate(users):
            tag = "odd" if i % 2 else "even"
            self.tree.insert("", tk.END,
                             iid=str(user["_id"]),
                             values=(user.get("first_name", ""),
                                     user.get("last_name", ""),
                                     user.get("birth_date", ""),
                                     user.get("birth_place", ""),
                                     user.get("phone_number", "")),
                             tags=(tag,))
        n = len(users)
        self.count_var.set(f"{n} user{'s' if n != 1 else ''}")
        self.status_var.set(f"{n} record(s) loaded.")

    def _on_search(self):
        q = self.search_var.get().strip()
        try:
            results = self.db.search_users(q) if q else None
        except ConnectionError as e:
            messagebox.showerror("Database Unreachable", str(e))
            self.status_var.set("Database connection lost.")
            return
        self.load_users(results)

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.selected_id = sel[0]
        vals = self.tree.item(self.selected_id)["values"]
        for (_, key, _ph), val in zip(FIELDS, vals):
            e = self.entries[key]
            e.delete(0, tk.END)
            e.insert(0, val)
            e.config(fg=C["text"])
        self.add_btn.config(state=tk.DISABLED)
        self.update_btn.config(state=tk.NORMAL)
        self.delete_btn.config(state=tk.NORMAL)

    def _sort_column(self, col, reverse):
        data = [(self.tree.set(k, col), k) for k in self.tree.get_children("")]
        data.sort(reverse=reverse)
        for idx, (_, k) in enumerate(data):
            self.tree.move(k, "", idx)
            self.tree.item(k, tags=("odd" if idx % 2 else "even",))
        self.tree.heading(col,
                          command=lambda: self._sort_column(col, not reverse))

    def clear_form(self):
        for _, key, placeholder in FIELDS:
            e = self.entries[key]
            e.delete(0, tk.END)
            e.insert(0, placeholder)
            e.config(fg=C["muted"])
        self.selected_id = None
        self.add_btn.config(state=tk.NORMAL)
        self.update_btn.config(state=tk.DISABLED)
        self.delete_btn.config(state=tk.DISABLED)
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def on_close(self):
        if self.db:
            self.db.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = UserManagementApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
