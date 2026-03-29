import tkinter as tk
from tkinter import scrolledtext
import re

class GeoCompiler:
    def __init__(self):
        self.tabla_simbolos = {}
        
    def compile(self, source):
        # --- 1. ANALIZADOR LÉXICO (Tokens) ---
        tokens_raw = re.findall(r'\b[A-Za-z0-9#]+\b', source)
        tokens_list = [f'{{"type": "word/num", "value": "{t}"}}' for t in tokens_raw]
        res_lexico = "[\n  " + ",\n  ".join(tokens_list) + "\n]"

        # --- 2. ANALIZADOR SINTÁCTICO (AST) ---
        ast_list = []
        elementos_para_dibujar = [] # Para el canvas
        i = 0
        self.tabla_simbolos = {"Canvas": "400x400"}
        
        while i < len(tokens_raw):
            t = tokens_raw[i].upper()
            try:
                if t == "PAPER" or t == "FONDO":
                    val = tokens_raw[i+1]
                    ast_list.append(f'{{ "type": "Call", "name": "Paper", "val": "{val}" }}')
                    self.tabla_simbolos["Background"] = val
                    elementos_para_dibujar.append(("RECT", val))
                    i += 2
                elif t == "LINE" or t == "LINEA":
                    coords = tokens_raw[i+1:i+5]
                    col = tokens_raw[i+5] if (i+5 < len(tokens_raw) and not tokens_raw[i+5].isdigit()) else "white"
                    ast_list.append(f'{{ "type": "Draw", "name": "Line", "coords": {coords} }}')
                    elementos_para_dibujar.append(("LINE", coords, col))
                    i += 5 if col == "white" else 6
                elif t == "CIRCULO":
                    args = tokens_raw[i+1:i+4]
                    col = tokens_raw[i+4] if (i+4 < len(tokens_raw) and not tokens_raw[i+4].isdigit()) else "red"
                    ast_list.append(f'{{ "type": "Draw", "name": "Circle", "args": {args} }}')
                    elementos_para_dibujar.append(("CIRCLE", args, col))
                    i += 4 if col == "red" else 5
                else: i += 1
            except: break

        res_sintactico = "{\n  \"type\": \"Drawing\",\n  \"body\": [\n    " + ",\n    ".join(ast_list) + "\n  ]\n}"

        # --- 3. TABLA DE SÍMBOLOS ---
        res_tabla = "ID          | VALOR\n----------------------\n"
        for k, v in self.tabla_simbolos.items():
            res_tabla += f"{k:11} | {v}\n"

        # --- 4. GENERADOR DE CÓDIGO (SVG) ---
        res_codigo = '<svg width="400" height="400">\n'
        for el in elementos_para_dibujar:
            if el[0] == "RECT": res_codigo += f'  <rect fill="{el[1]}"/>\n'
            elif el[0] == "LINE": res_codigo += f'  <line pts="{el[1]}" stroke="{el[2]}"/>\n'
        res_codigo += "</svg>"

        return res_lexico, res_sintactico, res_tabla, res_codigo, elementos_para_dibujar

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("GeoLang Compiler IDE - Full Edition")
        self.root.geometry("1300x750")
        self.root.configure(bg="#f0f0f0")
        self.compiler = GeoCompiler()

        # SUPERIOR: Editor y Botón
        top_frame = tk.Frame(root, bg="#f0f0f0")
        top_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(top_frame, text="CÓDIGO FUENTE:", font=("Arial", 10, "bold"), bg="#f0f0f0").pack(side=tk.LEFT)
        self.editor = tk.Text(top_frame, height=4, width=80, font=("Consolas", 12))
        self.editor.pack(side=tk.LEFT, padx=10)
        self.editor.insert("1.0", "PAPER black\nLINE 200 50 100 300 white\nLINE 100 300 300 300 white\nLINE 300 300 200 50 white")

        tk.Button(top_frame, text="▶ COMPILAR", bg="#2e7d32", fg="white", font=("Arial", 12, "bold"), 
                  command=self.execute, width=15).pack(side=tk.LEFT, padx=10)

        # MEDIO: El Canvas (Visual)
        self.canvas_frame = tk.Frame(root, bg="#ddd", bd=2, relief=tk.RIDGE)
        self.canvas_frame.pack(pady=5)
        self.canvas = tk.Canvas(self.canvas_frame, width=400, height=350, bg="white")
        self.canvas.pack()

        # INFERIOR: Las 4 Columnas de análisis
        self.bottom_pane = tk.Frame(root, bg="#f0f0f0")
        self.bottom_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.text_lex = self.create_column(self.bottom_pane, "Tokens (Lexer)", 0)
        self.text_ast = self.create_column(self.bottom_pane, "AST (Parser)", 1)
        self.text_sym = self.create_column(self.bottom_pane, "Symbol Table", 2)
        self.text_gen = self.create_column(self.bottom_pane, "Generated SVG", 3)

    def create_column(self, parent, title, col):
        frame = tk.Frame(parent, bg="white", bd=1, relief=tk.SOLID)
        frame.grid(row=0, column=col, sticky="nsew", padx=2)
        parent.grid_columnconfigure(col, weight=1)
        tk.Label(frame, text=title, bg="#444", fg="white", font=("Arial", 9, "bold")).pack(fill=tk.X)
        txt = scrolledtext.ScrolledText(frame, font=("Consolas", 8), bg="#fafafa", height=15)
        txt.pack(fill=tk.BOTH, expand=True)
        return txt

    def execute(self):
        source = self.editor.get("1.0", tk.END)
        lex, ast, sym, gen, draw_cmds = self.compiler.compile(source)
        
        # Actualizar textos
        for box, data in zip([self.text_lex, self.text_ast, self.text_sym, self.text_gen], [lex, ast, sym, gen]):
            box.delete("1.0", tk.END)
            box.insert(tk.END, data)

        # Dibujar en Canvas
        self.canvas.delete("all")
        for cmd in draw_cmds:
            if cmd[0] == "RECT":
                color = cmd[1] if not cmd[1].isdigit() else "black"
                self.canvas.config(bg=color)
            elif cmd[0] == "LINE":
                pts = [float(p) for p in cmd[1]]
                self.canvas.create_line(pts[0], pts[1], pts[2], pts[3], fill=cmd[2], width=2)
            elif cmd[0] == "CIRCLE":
                pts = [float(p) for p in cmd[1]]
                r = pts[2]
                self.canvas.create_oval(pts[0]-r, pts[1]-r, pts[0]+r, pts[1]+r, outline=cmd[2], width=2)

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()