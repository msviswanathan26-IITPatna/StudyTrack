"""Part 2 - hand-rolled algorithms operating on the live Student roster.

Every function here works on plain student dicts of the shape
{"id": int, "name": str, "email": str, "age": int} so the algorithms stay
decoupled from SQLAlchemy objects.
"""

from typing import List, Union


def insertion_sort_by_field(students: List[dict], field: str) -> List[dict]:
    """Sort `students` in place, ascending, by `field` ("age" or "name").

    Hand-written Insertion Sort:
      * outer loop starts from the second element,
      * inner while-loop shifts larger-valued elements one slot right,
      * the key is finally placed into the gap.

    No call to sorted() / list.sort() anywhere in this function.
    """
    for i in range(1, len(students)):
        key = students[i]
        j = i - 1
        # Shift every element larger than the key one position to the right.
        while j >= 0 and students[j][field] > key[field]:
            students[j + 1] = students[j]
            j -= 1
        # Final placement of the key into the gap left by the shifts.
        students[j + 1] = key
    return students


def binary_search_by_name(
    sorted_by_name_list: List[dict], name: str
) -> Union[dict, int]:
    """Iterative Binary Search over a list already sorted alphabetically by name.

    Returns the matching student dict, or -1 when the name is not present.
    Uses the overflow-safe midpoint formula mid = low + (high - low) // 2.
    """
    low = 0
    high = len(sorted_by_name_list) - 1
    while low <= high:
        mid = low + (high - low) // 2
        current_name = sorted_by_name_list[mid]["name"]
        if current_name == name:
            return sorted_by_name_list[mid]
        elif current_name < name:
            low = mid + 1
        else:
            high = mid - 1
    return -1


def format_roster_report(students: List[dict]) -> str:
    """One line per student: "[Age {age}] {name} <{email}>" - built with f-strings."""
    lines = []
    for student in students:
        lines.append(f"[Age {student['age']}] {student['name']} <{student['email']}>")
    return "\n".join(lines)


def count_students_meeting_min_age(students: List[dict], min_age: int) -> int:
    """Count students with age >= min_age using an explicit accumulator loop."""
    count = 0
    for student in students:
        if student["age"] >= min_age:
            count += 1
    return count
