import { useState } from "react";
import type { UserResponse } from "../../../api/generated/types/UserResponse.ts";
import type { UserUpdate } from "../../../api/generated/types/UserUpdate.ts";
import type { Role } from "../../../api/generated/types/Role.ts";
import { roleEnum } from "../../../api/generated/types/Role.ts";
import styles from "./userRow.module.css";

interface UserRowProps {
  user: UserResponse;
  onUpdate: (id: string, data: UserUpdate) => void;
  onDelete: (id: string) => void;
}

export default function UserRow({ user, onUpdate, onDelete }: UserRowProps) {
  const [editing, setEditing] = useState(false);
  const [username, setUsername] = useState(user.username);
  const [fullName, setFullName] = useState(user.profile.full_name);
  const [email, setEmail] = useState(user.email);
  const [role, setRole] = useState<Role>(user.role);

  function handleSave() {
    const trimmedUsername = username.trim();
    const trimmedEmail = email.trim();
    const trimmedFullName = fullName.trim();
    if (!trimmedUsername || !trimmedEmail || !trimmedFullName) return;

    const updates: UserUpdate = {};
    if (trimmedUsername !== user.username) updates.username = trimmedUsername;
    if (trimmedEmail !== user.email) updates.email = trimmedEmail;
    if (role !== user.role) updates.role = role;
    if (trimmedFullName !== user.profile.full_name) updates.profile = { full_name: trimmedFullName };
    if (Object.keys(updates).length > 0) {
      onUpdate(user.id, updates);
    }
    setEditing(false);
  }

  function handleCancel() {
    setUsername(user.username);
    setFullName(user.profile.full_name);
    setEmail(user.email);
    setRole(user.role);
    setEditing(false);
  }

  const createdAt = new Date(user.created_at);
  const dateLabel = isNaN(createdAt.getTime()) ? "—" : createdAt.toLocaleDateString();

  if (editing) {
    return (
      <tr className={styles.editingRow}>
        <td>
          <input
            className={styles.editInput}
            aria-label="Username"
            required
            minLength={1}
            maxLength={50}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
        </td>
        <td>
          <input
            className={styles.editInput}
            aria-label="Full name"
            required
            minLength={1}
            maxLength={100}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
          />
        </td>
        <td>
          <input
            className={styles.editInput}
            aria-label="Email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </td>
        <td>
          <select
            className={styles.editInput}
            aria-label="Role"
            value={role}
            onChange={(e) => setRole(e.target.value as Role)}
          >
            {Object.values(roleEnum).map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </td>
        <td className={styles.dateCell}>{dateLabel}</td>
        <td className={styles.actions}>
          <button
            className={styles.saveBtn}
            onClick={handleSave}
            disabled={!username.trim() || !email.trim() || !fullName.trim()}
            aria-label={`Save changes for ${user.username}`}
          >
            Save
          </button>
          <button
            className={styles.cancelBtn}
            onClick={handleCancel}
            aria-label={`Cancel editing ${user.username}`}
          >
            Cancel
          </button>
        </td>
      </tr>
    );
  }

  return (
    <tr>
      <td className={styles.usernameCell}>{user.username}</td>
      <td>{user.profile.full_name}</td>
      <td>{user.email}</td>
      <td>{user.role}</td>
      <td className={styles.dateCell}>{dateLabel}</td>
      <td className={styles.actions}>
        <button
          className={styles.editBtn}
          onClick={() => setEditing(true)}
          aria-label={`Edit user ${user.username}`}
        >
          Edit
        </button>
        <button
          className={styles.deleteBtn}
          onClick={() => onDelete(user.id)}
          aria-label={`Delete user ${user.username}`}
        >
          Delete
        </button>
      </td>
    </tr>
  );
}
