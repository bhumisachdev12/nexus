import { ArrowRight } from "lucide-react";

import { TaskNode } from "@/components/agents/task-node";
import type { OrchestrationTask } from "@/types/job";

/** Groups tasks into dependency layers (longest-path-from-root) so the DAG
 * reads left-to-right in execution order, without needing a full graph
 * layout library for what's usually a handful of tasks per objective.
 */
function computeLayers(tasks: OrchestrationTask[]): OrchestrationTask[][] {
  const byId = new Map(tasks.map((t) => [t.id, t]));
  const depth = new Map<string, number>();

  function depthOf(task: OrchestrationTask): number {
    if (depth.has(task.id)) return depth.get(task.id) as number;
    if (task.dependencies.length === 0) {
      depth.set(task.id, 0);
      return 0;
    }
    const maxParent = Math.max(
      ...task.dependencies.map((depId) => {
        const parent = byId.get(depId);
        return parent ? depthOf(parent) : 0;
      }),
    );
    const value = maxParent + 1;
    depth.set(task.id, value);
    return value;
  }

  for (const task of tasks) depthOf(task);

  const layers: OrchestrationTask[][] = [];
  for (const task of tasks) {
    const layer = depth.get(task.id) ?? 0;
    layers[layer] ??= [];
    layers[layer].push(task);
  }
  return layers;
}

export function TaskDag({ tasks }: { tasks: OrchestrationTask[] }) {
  const layers = computeLayers(tasks);

  return (
    <div className="flex items-start gap-2 overflow-x-auto pb-2">
      {layers.map((layer, i) => (
        <div key={i} className="flex items-center gap-2">
          <div className="flex flex-col gap-3">
            {layer.map((task) => (
              <TaskNode key={task.id} task={task} />
            ))}
          </div>
          {i < layers.length - 1 && (
            <ArrowRight className="size-5 shrink-0 text-muted-foreground" />
          )}
        </div>
      ))}
    </div>
  );
}
