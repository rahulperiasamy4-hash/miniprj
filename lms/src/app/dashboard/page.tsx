"use client";

import { useEffect, useState } from "react";
import { useSession, signOut } from "next-auth/react";
import { useRouter } from "next/navigation";
import Link from "next/link";

interface Enrollment {
  id: string;
  course: {
    id: string;
    title: string;
    description: string;
    createdBy: {
      name: string;
    };
  };
}

interface Course {
  id: string;
  title: string;
  description: string;
  createdBy: {
    name: string;
  };
  enrollments: any[];
}

export default function StudentDashboard() {
  const { data: session, status } = useSession();
  const router = useRouter();
  const [enrollments, setEnrollments] = useState<Enrollment[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (status === "unauthenticated") {
      router.push("/login");
    }
  }, [status, router]);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [enrollRes, coursesRes] = await Promise.all([
          fetch("/api/enrollments"),
          fetch("/api/courses"),
        ]);

        const enrollData = await enrollRes.json();
        const coursesData = await coursesRes.json();

        setEnrollments(enrollData);
        setCourses(coursesData);
      } catch (error) {
        console.error("Error fetching data:", error);
      } finally {
        setLoading(false);
      }
    };

    if (session) {
      fetchData();
    }
  }, [session]);

  const handleEnroll = async (courseId: string) => {
    try {
      const res = await fetch("/api/enrollments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ courseId }),
      });

      if (res.ok) {
        // Refresh enrollments
        const enrollRes = await fetch("/api/enrollments");
        const enrollData = await enrollRes.json();
        setEnrollments(enrollData);
      }
    } catch (error) {
      console.error("Error enrolling:", error);
    }
  };

  const enrolledCourseIds = enrollments.map((e) => e.course.id);

  if (status === "loading" || loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="text-center">
          <div className="mb-4 inline-block h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent"></div>
          <p className="text-gray-600">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow">
        <div className="mx-auto max-w-7xl px-6 py-4 sm:px-8">
          <div className="flex items-center justify-between">
            <h1 className="text-2xl font-bold text-gray-900">LMS - Student Dashboard</h1>
            <div className="flex items-center gap-4">
              <span className="text-sm text-gray-600">{session?.user?.email}</span>
              <button
                onClick={() => signOut({ redirect: true, callbackUrl: "/login" })}
                className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8 sm:px-8">
        {/* Stats */}
        <div className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-lg bg-white p-6 shadow">
            <p className="text-sm text-gray-600">Enrolled Courses</p>
            <p className="mt-2 text-3xl font-bold text-indigo-600">{enrollments.length}</p>
          </div>
          <div className="rounded-lg bg-white p-6 shadow">
            <p className="text-sm text-gray-600">Available Courses</p>
            <p className="mt-2 text-3xl font-bold text-blue-600">{courses.length}</p>
          </div>
          <div className="rounded-lg bg-white p-6 shadow">
            <p className="text-sm text-gray-600">Progress</p>
            <p className="mt-2 text-3xl font-bold text-green-600">
              {Math.round((enrollments.length / (courses.length || 1)) * 100)}%
            </p>
          </div>
        </div>

        {/* Enrolled Courses */}
        <section className="mb-12">
          <h2 className="mb-4 text-xl font-bold text-gray-900">My Courses</h2>
          {enrollments.length === 0 ? (
            <div className="rounded-lg bg-white p-8 text-center shadow">
              <p className="text-gray-600">You haven't enrolled in any courses yet.</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {enrollments.map((enrollment) => (
                <div key={enrollment.id} className="rounded-lg bg-white p-6 shadow hover:shadow-lg">
                  <h3 className="font-bold text-gray-900">{enrollment.course.title}</h3>
                  <p className="mt-2 text-sm text-gray-600">{enrollment.course.description}</p>
                  <p className="mt-2 text-xs text-gray-500">
                    Instructor: {enrollment.course.createdBy.name}
                  </p>
                  <Link
                    href={`/dashboard/course/${enrollment.course.id}`}
                    className="mt-4 inline-block rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
                  >
                    Open Course
                  </Link>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Available Courses */}
        <section>
          <h2 className="mb-4 text-xl font-bold text-gray-900">Browse All Courses</h2>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {courses.map((course) => (
              <div key={course.id} className="rounded-lg bg-white p-6 shadow hover:shadow-lg">
                <h3 className="font-bold text-gray-900">{course.title}</h3>
                <p className="mt-2 text-sm text-gray-600">{course.description}</p>
                <p className="mt-2 text-xs text-gray-500">
                  Instructor: {course.createdBy.name}
                </p>
                {enrolledCourseIds.includes(course.id) ? (
                  <div className="mt-4 rounded-lg bg-green-50 px-3 py-2 text-center text-sm font-medium text-green-600">
                    ✓ Enrolled
                  </div>
                ) : (
                  <button
                    onClick={() => handleEnroll(course.id)}
                    className="mt-4 w-full rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
                  >
                    Enroll Now
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
