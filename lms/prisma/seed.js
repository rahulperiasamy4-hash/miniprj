#!/usr/bin/env node

const { PrismaClient } = require("@prisma/client");
const bcrypt = require("bcryptjs");

const prisma = new PrismaClient();

async function main() {
  console.log("🌱 Seeding database with demo data...");

  // Clear existing data
  await prisma.quizResult.deleteMany();
  await prisma.attendance.deleteMany();
  await prisma.quiz.deleteMany();
  await prisma.module.deleteMany();
  await prisma.enrollment.deleteMany();
  await prisma.course.deleteMany();
  await prisma.user.deleteMany();

  // Create demo users
  const hashedPassword = await bcrypt.hash("password", 10);

  const admin = await prisma.user.create({
    data: {
      email: "admin@test.com",
      password: hashedPassword,
      name: "Admin User",
      role: "ADMIN",
    },
  });

  const teacher = await prisma.user.create({
    data: {
      email: "teacher@test.com",
      password: hashedPassword,
      name: "John Teacher",
      role: "TEACHER",
    },
  });

  const student1 = await prisma.user.create({
    data: {
      email: "student@test.com",
      password: hashedPassword,
      name: "Jane Student",
      role: "STUDENT",
    },
  });

  const student2 = await prisma.user.create({
    data: {
      email: "student2@test.com",
      password: hashedPassword,
      name: "John Student",
      role: "STUDENT",
    },
  });

  // Create demo courses
  const course1 = await prisma.course.create({
    data: {
      title: "Introduction to Web Development",
      description: "Learn the fundamentals of HTML, CSS, and JavaScript.",
      createdById: teacher.id,
    },
  });

  const course2 = await prisma.course.create({
    data: {
      title: "Advanced React Patterns",
      description: "Master advanced React concepts and patterns.",
      createdById: teacher.id,
    },
  });

  // Create enrollments
  await prisma.enrollment.create({
    data: {
      studentId: student1.id,
      courseId: course1.id,
    },
  });

  await prisma.enrollment.create({
    data: {
      studentId: student2.id,
      courseId: course1.id,
    },
  });

  await prisma.enrollment.create({
    data: {
      studentId: student1.id,
      courseId: course2.id,
    },
  });

  // Create modules
  const module1 = await prisma.module.create({
    data: {
      courseId: course1.id,
      title: "HTML Basics",
      content: "Learn the structure of HTML documents...",
      order: 1,
    },
  });

  const module2 = await prisma.module.create({
    data: {
      courseId: course1.id,
      title: "CSS Styling",
      content: "Master CSS for beautiful web pages...",
      order: 2,
    },
  });

  // Create quizzes
  const quiz1 = await prisma.quiz.create({
    data: {
      moduleId: module1.id,
      title: "HTML Basics Quiz",
      questions: JSON.stringify([
        {
          id: 1,
          question: "What does HTML stand for?",
          options: [
            "Hyper Text Markup Language",
            "High Tech Modern Language",
            "Home Tool Markup Language",
          ],
          correctAnswer: 0,
        },
        {
          id: 2,
          question: "Which tag is used for the largest heading?",
          options: ["<h1>", "<h6>", "<header>"],
          correctAnswer: 0,
        },
      ]),
    },
  });

  // Create quiz results
  await prisma.quizResult.create({
    data: {
      userId: student1.id,
      quizId: quiz1.id,
      answers: JSON.stringify([0, 0]),
      score: 100,
    },
  });

  await prisma.quizResult.create({
    data: {
      userId: student2.id,
      quizId: quiz1.id,
      answers: JSON.stringify([0, 1]),
      score: 50,
    },
  });

  // Create attendance records
  const today = new Date();
  await prisma.attendance.create({
    data: {
      userId: student1.id,
      courseId: course1.id,
      date: today,
      status: "PRESENT",
    },
  });

  await prisma.attendance.create({
    data: {
      userId: student2.id,
      courseId: course1.id,
      date: today,
      status: "ABSENT",
    },
  });

  console.log("✅ Database seeded successfully!");
  console.log("\n📝 Demo Credentials:");
  console.log("   Admin: admin@test.com / password");
  console.log("   Teacher: teacher@test.com / password");
  console.log("   Student: student@test.com / password");
  console.log("   Student 2: student2@test.com / password");
}

main()
  .catch((e) => {
    console.error("❌ Error seeding database:", e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
