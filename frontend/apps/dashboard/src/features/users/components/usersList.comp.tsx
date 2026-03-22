import { useEffect, useState } from "react";
import { useReadUsersApiUsersGet, readUsersApiUsersGetQueryKey } from "../../../api/generated/hooks/useReadUsersApiUsersGet";
import { useUserPostApiUsersPost } from "../../../api/generated/hooks/useUserPostApiUsersPost";
import { useUserDeleteApiUsersPublicIdDelete } from "../../../api/generated/hooks/useUserDeleteApiUsersPublicIdDelete";
import { useUserPatchApiUsersPublicIdPatch } from "../../../api/generated/hooks/useUserPatchApiUsersPublicIdPatch";
import { useQueryClient } from "@tanstack/react-query";
import CreateUser from "./createUser.comp";
import UserRow from "./userRow.comp";
import styles from "./usersList.module.css";

const PAGE_SIZE = 10;

export default function UsersList() {
  const [page, setPage] = useState(1);
  const [createError, setCreateError] = useState<string | null>(null);
  const [tableError, setTableError] = useState<string | null>(null);
  const [formKey, setFormKey] = useState(0);
  const queryClient = useQueryClient();
  const { data, error, isLoading } = useReadUsersApiUsersGet({ page, page_size: PAGE_SIZE });

  const invalidateList = () => queryClient.invalidateQueries({ queryKey: readUsersApiUsersGetQueryKey() });

  const { mutate: createUser, isPending: isCreating } = useUserPostApiUsersPost({
    mutation: {
      onSuccess: () => {
        setCreateError(null);
        setFormKey((k) => k + 1);
        invalidateList();
      },
      onError: () => setCreateError("Failed to create user. Username or email may already be taken."),
    },
  });

  const { mutate: deleteUser } = useUserDeleteApiUsersPublicIdDelete({
    mutation: {
      onSuccess: () => {
        setTableError(null);
        invalidateList();
      },
      onError: () => setTableError("Failed to delete user"),
    },
  });

  const { mutate: updateUser } = useUserPatchApiUsersPublicIdPatch({
    mutation: {
      onSuccess: () => {
        setTableError(null);
        invalidateList();
      },
      onError: () => setTableError("Failed to update user"),
    },
  });

  const totalPages = Math.max(1, Math.ceil((data?.total ?? 0) / PAGE_SIZE));

  useEffect(() => {
    if (page > totalPages) setPage(totalPages);
  }, [page, totalPages]);

  if (isLoading) return <p className={styles.status}>Loading...</p>;
  if (error) return <p className={styles.status}>Failed to load users</p>;

  return (
    <>
      <CreateUser
        key={formKey}
        onSubmit={(user) => createUser({ data: user })}
        isPending={isCreating}
        error={createError}
      />
      {tableError && <p className={styles.status}>{tableError}</p>}
      <table className={styles.table}>
        <thead>
          <tr>
            <th>Username</th>
            <th>Full Name</th>
            <th>Email</th>
            <th>Role</th>
            <th>Created</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data?.items?.length === 0 ? (
            <tr><td colSpan={6} className={styles.empty}>No users yet</td></tr>
          ) : data?.items?.map((user) => (
            <UserRow
              key={user.id}
              user={user}
              onUpdate={(id, updates) => updateUser({ public_id: id, data: updates })}
              onDelete={(id) => deleteUser({ public_id: id })}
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
