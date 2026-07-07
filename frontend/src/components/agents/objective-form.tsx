"use client";

import { Loader2, Sparkles } from "lucide-react";
import { useForm } from "react-hook-form";

import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface ObjectiveFormValues {
  objective: string;
}

interface ObjectiveFormProps {
  onSubmit: (objective: string) => void;
  isRunning: boolean;
}

export function ObjectiveForm({ onSubmit, isRunning }: ObjectiveFormProps) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ObjectiveFormValues>({ defaultValues: { objective: "" } });

  function submit(values: ObjectiveFormValues) {
    onSubmit(values.objective.trim());
    reset();
  }

  return (
    <form onSubmit={handleSubmit(submit)} className="flex flex-col gap-2">
      <Textarea
        placeholder="Describe an objective — e.g. “Research the best vector databases, compare them, and produce a recommendation.”"
        rows={3}
        disabled={isRunning}
        {...register("objective", { required: "An objective is required", minLength: 3 })}
      />
      {errors.objective && (
        <p className="text-xs text-destructive">{errors.objective.message}</p>
      )}
      <Button type="submit" disabled={isRunning} className="self-end gap-2">
        {isRunning ? <Loader2 className="size-4 animate-spin" /> : <Sparkles className="size-4" />}
        {isRunning ? "Running…" : "Run agent"}
      </Button>
    </form>
  );
}
