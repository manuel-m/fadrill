import type { TaskResponse } from "../../../api/generated/types/TaskResponse";
import styles from "./taskCard.module.css";

interface TaskCardProps {
  task: TaskResponse;
  onToggle: (id: string) => void;
  onDelete: (id: string) => void;
}

const PRIORITY_LABEL: Record<number, { label: string; className: string }> = {
  1: { label: "Low", className: styles.priorityLow },
  2: { label: "Medium", className: styles.priorityMedium },
  3: { label: "High", className: styles.priorityHigh },
  4: { label: "Urgent", className: styles.priorityUrgent },
  5: { label: "Critical", className: styles.priorityCritical },
};

export default function TaskCard({ task, onToggle, onDelete }: TaskCardProps) {
  const priority = PRIORITY_LABEL[task.priority ?? 1] ?? { label: String(task.priority), className: "" };

  return (
    <tr className={task.completed ? styles.rowCompleted : ""}>
      <td className={styles.titleCell}>{task.title}</td>
      <td className={styles.descCell}>{task.description ?? <span className={styles.empty}>—</span>}</td>
      <td><span className={`${styles.badge} ${priority.className}`}>{priority.label}</span></td>
      <td>
        <span className={task.completed ? styles.statusDone : styles.statusPending}>
          {task.completed ? "Done" : "Pending"}
        </span>
      </td>
      <td className={styles.actions}>
        <button
          className={styles.toggleBtn}
          onClick={() => onToggle(task.id)}
          aria-label={`Mark "${task.title}" as ${task.completed ? "pending" : "complete"}`}
        >
          {task.completed ? "Undo" : "Complete"}
        </button>
        <button
          className={styles.deleteBtn}
          onClick={() => onDelete(task.id)}
          aria-label={`Delete task "${task.title}"`}
        >
          Delete
        </button>
      </td>
    </tr>
  );
}
