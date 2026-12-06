# Todo App

Aplicación web de lista de tareas en Python puro (sin dependencias externas).

## Ejecutar

```bash
python app.py
```

Abrir http://localhost:8000

## API

- `GET /api/tasks` — lista tareas
- `POST /api/tasks` — crear tarea `{ "title": "..." }`
- `DELETE /api/tasks/<id>` — eliminar tarea

Las tareas se guardan en `tasks.json`.
