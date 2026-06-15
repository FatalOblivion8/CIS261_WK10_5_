from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional
import statistics
import sys
import termios
import tty

STORAGE_FILE = Path("student_grades.txt")


@dataclass
class Student:
    student_id: str
    first_name: str
    last_name: str
    test1: float
    test2: float
    test3: float
    average: float = field(init=False)
    grade: str = field(init=False)

    def __post_init__(self) -> None:
        self.average = self.calculate_average()
        self.grade = self.calculate_letter_grade()

    def calculate_average(self) -> float:
        return statistics.mean([self.test1, self.test2, self.test3])

    def calculate_letter_grade(self) -> str:
        avg = self.average
        if avg >= 90:
            return "A"
        if avg >= 80:
            return "B"
        if avg >= 70:
            return "C"
        if avg >= 60:
            return "D"
        return "F"

    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def to_record(self) -> str:
        return "|".join(
            [
                self.full_name(),
                self.student_id,
                f"{self.test1:.2f}",
                f"{self.test2:.2f}",
                f"{self.test3:.2f}",
                f"{self.average:.2f}",
                self.grade,
            ]
        )

    def report_line(self) -> str:
        return (
            f"{self.student_id:<10} {self.full_name():<22} "
            f"{self.test1:6.2f} {self.test2:6.2f} {self.test3:6.2f} "
            f"{self.average:7.2f} {self.grade}"
        )


class StudentManager:
    def __init__(self):
        self.students: Dict[str, Student] = {}

    def add_student(
        self,
        student_id: str,
        first_name: str,
        last_name: str,
        scores: List[float],
    ) -> Student:
        if student_id in self.students:
            raise ValueError(f"Student ID '{student_id}' already exists.")
        if len(scores) != 3:
            raise ValueError("Three test scores are required.")
        for score in scores:
            if score < 0 or score > 100:
                raise ValueError("Score must be between 0 and 100.")
        student = Student(
            student_id=student_id,
            first_name=first_name,
            last_name=last_name,
            test1=scores[0],
            test2=scores[1],
            test3=scores[2],
        )
        self.students[student_id] = student
        return student

    def get_student(self, student_id: str) -> Optional[Student]:
        return self.students.get(student_id)

    def search_by_name(self, query: str) -> List[Student]:
        normalized = query.strip().lower()
        return [
            student
            for student in self.students.values()
            if normalized in student.full_name().lower()
        ]

    def all_students(self) -> List[Student]:
        return sorted(self.students.values(), key=lambda s: (s.last_name, s.first_name))

    def class_statistics(self) -> Optional[dict]:
        if not self.students:
            return None
        averages = [student.average for student in self.students.values()]
        return {
            "highest": max(averages),
            "lowest": min(averages),
            "class_average": statistics.mean(averages),
        }

    def save_to_file(self, path: Path) -> bool:
        try:
            with path.open("w", encoding="utf-8") as file:
                for student in self.all_students():
                    file.write(student.to_record() + "\n")
            return True
        except OSError as error:
            print(f"Error saving records to '{path}': {error}")
            return False

    def load_from_file(self, path: Path) -> None:
        if not path.exists():
            return
        try:
            with path.open("r", encoding="utf-8") as file:
                for lineno, line in enumerate(file, start=1):
                    line = line.strip()
                    if not line:
                        continue
                    parts = line.split("|")
                    if len(parts) != 7:
                        print(f"Skipping invalid record on line {lineno}.")
                        continue
                    full_name, student_id, t1, t2, t3, avg, grade = parts
                    name_parts = full_name.split(" ", 1)
                    if len(name_parts) != 2:
                        print(f"Skipping invalid name on line {lineno}.")
                        continue
                    first_name, last_name = name_parts
                    try:
                        scores = [float(t1), float(t2), float(t3)]
                    except ValueError:
                        print(f"Skipping invalid scores on line {lineno}.")
                        continue
                    try:
                        self.add_student(student_id, first_name, last_name, scores)
                    except ValueError as error:
                        print(f"Skipping duplicate or invalid record on line {lineno}: {error}")
        except OSError as error:
            print(f"Error loading records from '{path}': {error}")

    def report(self) -> str:
        if not self.students:
            return "No students in the system yet."
        lines = [
            "Student Records Report",
            "----------------------",
            "ID         Name                  Test1 Test2 Test3   Avg Grade",
            "----------------------------------------------------------------",
        ]
        for student in self.all_students():
            lines.append(student.report_line())
        return "\n".join(lines)


def prompt_nonempty(prompt_text: str) -> str:
    while True:
        value = input(prompt_text).strip()
        if value:
            return value
        print("Input cannot be empty. Please try again.")


def prompt_score(prompt_text: str) -> float:
    while True:
        line = input(prompt_text).strip()
        try:
            value = float(line)
            if 0 <= value <= 100:
                return value
            print("Score must be between 0 and 100.")
        except ValueError:
            print("Invalid number. Please enter a numeric score.")


def get_menu_choice() -> str:
    sys.stdout.write("Choose an option or press ESC to exit: ")
    sys.stdout.flush()
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        choice = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    sys.stdout.write("\n")
    sys.stdout.flush()
    return choice


def save_records(manager: StudentManager) -> None:
    if manager.save_to_file(STORAGE_FILE):
        print(f"Saved {len(manager.students)} student records to '{STORAGE_FILE.name}'.")
    else:
        print("Could not save student records.")


def load_records(manager: StudentManager) -> None:
    manager.load_from_file(STORAGE_FILE)
    if STORAGE_FILE.exists():
        print(f"Loaded existing student records from '{STORAGE_FILE.name}'.")
    else:
        print(f"No existing record file found. Starting a new registry.")


def display_class_statistics(manager: StudentManager) -> None:
    stats = manager.class_statistics()
    if stats is None:
        print("No students available to calculate statistics.")
        return
    print("\nClass Statistics")
    print("--------------")
    print(f"Highest average: {stats['highest']:.2f}")
    print(f"Lowest average:  {stats['lowest']:.2f}")
    print(f"Class average:   {stats['class_average']:.2f}")


def main() -> None:
    manager = StudentManager()
    manager.load_from_file(STORAGE_FILE)

    actions = {
        "1": "Add a new student",
        "2": "View all student records",
        "3": "View class statistics",
        "4": "Search for a student by name",
        "5": "Save records to file",
    }

    while True:
        print("\nStudent Records Manager")
        print("=======================")
        for key, label in actions.items():
            print(f"{key}. {label}")
        print("Press ESC at any time to exit.")

        choice = get_menu_choice()
        if choice == "\x1b":
            print("Exiting and saving records.")
            manager.save_to_file(STORAGE_FILE)
            break

        if choice == "1":
            student_id = prompt_nonempty("Student ID: ")
            first_name = prompt_nonempty("First name: ")
            last_name = prompt_nonempty("Last name: ")
            scores = [
                prompt_score("Enter Test 1 score (0-100): "),
                prompt_score("Enter Test 2 score (0-100): "),
                prompt_score("Enter Test 3 score (0-100): "),
            ]
            try:
                student = manager.add_student(student_id, first_name, last_name, scores)
                manager.save_to_file(STORAGE_FILE)
                print(f"Added {student.full_name()} with ID {student.student_id}.")
            except ValueError as error:
                print(error)

        elif choice == "2":
            print(manager.report())

        elif choice == "3":
            display_class_statistics(manager)

        elif choice == "4":
            query = prompt_nonempty("Enter student name to search: ")
            matches = manager.search_by_name(query)
            if not matches:
                print(f"No students found matching '{query}'.")
            else:
                print("\nSearch Results")
                print("--------------")
                for student in matches:
                    print(student.report_line())

        elif choice == "5":
            manager.save_to_file(STORAGE_FILE)
            print(f"Saved {len(manager.students)} student records to '{STORAGE_FILE.name}'.")

        else:
            print("Please choose a valid menu option.")


if __name__ == "__main__":
    main()
