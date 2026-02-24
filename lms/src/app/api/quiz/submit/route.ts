import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/auth";
import { prisma } from "@/lib/prisma";

export async function POST(request: NextRequest) {
  try {
    const session = await auth();

    if (!session) {
      return NextResponse.json(
        { error: "Unauthorized" },
        { status: 401 }
      );
    }

    const { quizId, answers } = await request.json();

    if (!quizId || !answers) {
      return NextResponse.json(
        { error: "Missing required fields" },
        { status: 400 }
      );
    }

    const quiz = await prisma.quiz.findUnique({
      where: { id: quizId },
    });

    if (!quiz) {
      return NextResponse.json(
        { error: "Quiz not found" },
        { status: 404 }
      );
    }

    // Simple auto-grading: count correct answers
    const questions = (quiz.questions as any[]) || [];
    let score = 0;
    const maxScore = questions.length;

    questions.forEach((question, index) => {
      if (answers[index] === question.correctAnswer) {
        score++;
      }
    });

    const percentage = maxScore > 0 ? (score / maxScore) * 100 : 0;

    // Check if already submitted
    const existing = await prisma.quizResult.findUnique({
      where: {
        userId_quizId: {
          userId: session.user?.id as string,
          quizId,
        },
      },
    });

    if (existing) {
      return NextResponse.json(
        { error: "You have already submitted this quiz" },
        { status: 400 }
      );
    }

    const result = await prisma.quizResult.create({
      data: {
        userId: session.user?.id as string,
        quizId,
        answers,
        score: percentage,
      },
    });

    return NextResponse.json(result, { status: 201 });
  } catch (error) {
    console.error("Error submitting quiz:", error);
    return NextResponse.json(
      { error: "Failed to submit quiz" },
      { status: 500 }
    );
  }
}
