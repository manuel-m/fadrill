import { useEffect, useState } from "react";
import { useReadTasksApiTasksGet, readTasksApiTasksGetQueryKey } from "../../../api/generated/hooks/useReadTasksApiTasksGet";
import { useTaskPostApiTasksPost } from "../../../api/generated/hooks/useTaskPostApiTasksPost";
import { useTaskDeleteApiTasksPublicIdDelete } from "../../../api/generated/hooks/useTaskDeleteApiTasksPublicIdDelete";
import { useTaskPatchApiTasksPublicIdPatch } from "../../../api/generated/hooks/useTaskPatchApiTasksPublicIdPatch";
import { useQueryClient } from "@tanstack/react-query";
import CreateTask from "./createTask.comp";
import TaskCard from "./taskCard.comp";
import styles from "./tasksList.module.css";

const PAGE_SIZE = 10;

export default function TasksList() {
  const [page, setPage] = useState(1);
  const [createError, setCreateError] = useState<string | null>(null);
  const [tableError, setTableError] = useState<string | null>(null);
  const [formKey, setFormKey] = useState(0);
  const queryClient = useQueryClient();
  const { data, error, isLoading } = useReadTasksApiTasksGet({ page, page_size: PAGE_SIZE });

  const invalidateList = () => queryClient.invalidateQueries({ queryKey: readTasksApiTasksGetQueryKey() });

  const { mutate: createTask, isPending: isCreating } = useTaskPostApiTasksPost({
    mutation: {
      onSuccess: () => {
        setCreateError(null);
        setFormKey((k) => k + 1);
        invalidateList();
      },
      onError: () => setCreateError("Failed to create task"),
    },
  });

  const { mutate: deleteTask } = useTaskDeleteApiTasksPublicIdDelete({
    mutation: {
      onSuccess: () => {
        setTableError(null);
        invalidateList();
      },
      onError: () => setTableError("Failed to delete task"),
    },
  });

  const { mutate: toggleTask } = useTaskPatchApiTasksPublicIdPatch({
    mutation: {
      onSuccess: () => {
        setTableError(null);
        invalidateList();
      },
      onError: () => setTableError("Failed to update task"),
    },
  });

  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE));

  useEffect(() => {
    if (page > totalPages) setPage(totalPages);
  }, [page, totalPages]);

  if (isLoading) return <p className={styles.status}>Loading...</p>;
  if (error) return <p className={styles.status}>Failed to load tasks</p>;

  return (
    <>
      <CreateTask
        key={formKey}
        onSubmit={(task) => createTask({ data: task })}
        isPending={isCreating}
        error={createError}
      />
      {tableError && <p className={styles.status}>{tableError}</p>}
      <table className={styles.table}>
        <thead>
          <tr>
            <th>Title</th>
            <th>Description</th>
            <th>Priority</th>
            <th>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data?.items?.length === 0 ? (
            <tr><td colSpan={5} className={styles.empty}>No tasks yet</td></tr>
          ) : data?.items?.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              onToggle={(id) => toggleTask({ public_id: id, data: { completed: !task.completed } })}
              onDelete={(id) => deleteTask({ public_id: id })}
            />
          ))}
        </tbody>
      </table>
      {totalPages > 1 && (
        <div className={styles.pagination}>
          <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            Previous
          </button>
          <span>Page {page} of {totalPages}</span>
          <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
            Next
          </button>
        </div>
      )}
    </>
  );
}
