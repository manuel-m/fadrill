import { useState } from "react";
import styles from "./createTask.module.css";

interface CreateTaskProps {
  onSubmit: (task: { title: string; description?: string; priority: number }) => void;
  isPending: boolean;
  error: string | null;
}

export default function CreateTask({ onSubmit, isPending, error }: CreateTaskProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState(1);

  function handleSubmit(e: React.SubmitEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmed = title.trim();
    if (!trimmed) return;
    onSubmit({
      title: trimmed,
      description: description.trim() || undefined,
      priority,
    });
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <div className={styles.field}>
        <label htmlFor="task-title">Title</label>
        <input
          id="task-title"
          className={styles.titleInput}
          type="text"
          required
          minLength={1}
          maxLength={100}
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
      </div>
      <div className={styles.field}>
        <label htmlFor="task-desc">Description</label>
        <input
          id="task-desc"
          className={styles.descInput}
          type="text"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
      </div>
      <div className={styles.field}>
        <label htmlFor="task-priority">Priority</label>
        <select
          id="task-priority"
          value={priority}
          onChange={(e) => setPriority(Number(e.target.value))}
        >
          <option value={1}>Low</option>
          <option value={2}>Medium</option>
          <option value={3}>High</option>
          <option value={4}>Urgent</option>
          <option value={5}>Critical</option>
        </select>
      </div>
      <button className={styles.submitBtn} type="submit" disabled={isPending || !title.trim()}>
        {isPending ? "Adding..." : "Add Task"}
      </button>
      {error && <p className={styles.error}>{error}</p>}
    </form>
  );
}
