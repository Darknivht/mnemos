/**
 * Sources & Evidence (Phase 1C): honest structural placeholder. Evidence
 * inspection is a core future capability (FR-073/076); nothing is indexed yet.
 */
import { PageHeader } from "../components/layout/PageHeader";
import { EmptyState } from "../components/ui/EmptyState";

export default function SourcesPage() {
  return (
    <>
      <PageHeader
        title="Sources & Evidence"
        description="Every answer in MNEMOS will link to the exact passage, document version and location that supports it. This area will let you inspect that evidence."
      />
      <EmptyState
        title="No sources yet"
        description="Document submission and evidence indexing arrive in the ingestion and retrieval phases. When they do, each source will show its versions, locations and revision status here."
      />
    </>
  );
}
