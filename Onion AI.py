# app.py - Versión con GUI simple usando Tkinter para Ferni AI
# Simplificada: Solo analiza por ID de video (más cómodo)

import tkinter as tk
from tkinter import scrolledtext, messagebox

from AI import analyze_video, format_insights_as_text, get_video_title  # Importa las funciones de AI.py


def analyze_video_func():
    video_id_input = entry_video.get().strip()

    if not video_id_input:
        messagebox.showerror("Error", "Ingresa un ID de video válido.")
        return

    try:
        # Obtiene el título
        title = get_video_title(video_id_input)
        result_text.insert(tk.END, f"Analizando video: {title}\n\n")

        # Analiza el video
        insights = analyze_video(video_id_input)

        # Muestra el resultado formateado bonito (solo resumen detallado dividido)
        pretty_text = format_insights_as_text(insights)
        result_text.insert(tk.END, "RESULTADO:\n")
        result_text.insert(tk.END, pretty_text + "\n\n")

        result_text.see(tk.END)  # Scroll al final
    except Exception as e:
        messagebox.showerror("Error", f"Ocurrió un error: {str(e)}")


# Crea la ventana principal
root = tk.Tk()
root.title("Ferni AI - Analizador de Videos en YouTube")
root.geometry("600x450")  # Ajusté el tamaño para las instrucciones

# Instrucciones claras para el usuario
instructions_text = """
Instrucciones:
- Ingresa el ID del video de YouTube que quieres analizar.
- El ID es la parte después de 'v=' en la URL (ej: para https://www.youtube.com/watch?v=dQw4w9WgXcQ, el ID es 'dQw4w9WgXcQ').
- La app descargará el audio, lo transcribirá y generará un resumen detallado dividido en secciones (introducción, temática, enseñanzas, creatividad/innovación, conclusiones), adaptable a cualquier tipo de video.
- ¡Simple y cómodo!
"""
instructions_label = tk.Label(root, text=instructions_text, justify=tk.LEFT, wraplength=550)
instructions_label.pack(pady=10, padx=10)

# Etiqueta y campo para ID del video (ahora el único requerido)
label_video = tk.Label(root, text="ID del Video:")
label_video.pack(pady=5)

entry_video = tk.Entry(root, width=50)
entry_video.pack(pady=5)

# Botón para analizar
button = tk.Button(root, text="Analizar", command=analyze_video_func)
button.pack(pady=10)

# Área de texto con scroll para resultados
result_text = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=70, height=15)
result_text.pack(pady=10, padx=10)

# Inicia la app
root.mainloop()