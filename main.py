"""Smart to-do list for the terminal. Tasks are saved to todo_data.json."""

import json
import datetime
from enum import Enum
from typing import List, Dict, Optional
import os

# Higher number = more urgent. The numbers are also what gets saved to disk.
class Priority(Enum):
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4

class TodoItem:
    """One task, plus the code to turn it into JSON and back."""

    def __init__(self, title: str, priority: Priority, daily: bool = False, completed: bool = False,
                 due_date: Optional[datetime.date] = None):
        self.title = title
        self.priority = priority
        self.daily = daily
        self.completed = completed
        self.due_date = due_date
        self.created_date = datetime.datetime.now().date()
        self.completed_date = None
    
    def complete(self):
        self.completed = True
        self.completed_date = datetime.datetime.now().date()
    
    def is_due(self):
        """True if the task is due today or overdue."""
        return self.due_date is not None and self.due_date <= datetime.date.today()

    def due_label(self):
        """Short text for the lists, like ' (due 2026-12-24)'."""
        if not self.due_date or self.completed:
            return ""
        if self.due_date < datetime.date.today():
            return f" ⚠️ overdue since {self.due_date}"
        return " (due today)" if self.is_due() else f" (due {self.due_date})"

    def reset(self):
        # Only daily tasks come back. One-off tasks stay done.
        if self.daily:
            self.completed = False
            self.completed_date = None
    
    def to_dict(self):
        # JSON has no date type, so dates are stored as text like 2026-12-22.
        return {
            'title': self.title,
            'priority': self.priority.value,
            'daily': self.daily,
            'completed': self.completed,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_date': self.created_date.isoformat(),
            'completed_date': self.completed_date.isoformat() if self.completed_date else None
        }
    
    @classmethod
    def from_dict(cls, data):
        item = cls(
            title=data['title'],
            priority=Priority(data['priority']),
            daily=data['daily'],
            completed=data['completed']
        )
        item.created_date = datetime.date.fromisoformat(data['created_date'])
        if data.get('due_date'):  # files saved before due dates existed lack this
            item.due_date = datetime.date.fromisoformat(data['due_date'])
        if data['completed_date']:
            item.completed_date = datetime.date.fromisoformat(data['completed_date'])
        return item

class SmartTodoList:
    """The list itself. Every change is saved to disk right away."""

    def __init__(self, filename: str = "todo_data.json"):
        self.filename = filename
        self.items: List[TodoItem] = []
        self.load_data()
    
    def add_item(self, title: str, priority: Priority, daily: bool = False,
                 due_date: Optional[datetime.date] = None):
        """Add a new todo item"""
        item = TodoItem(title, priority, daily, due_date=due_date)
        self.items.append(item)
        self.save_data()
    
    def complete_item(self, index: int):
        """Mark an item as completed. Raises IndexError if there is no such item."""
        self._check_index(index)
        self.items[index].complete()
        self.save_data()
    
    def remove_item(self, index: int):
        """Remove an item from the list. Raises IndexError if there is no such item."""
        self._check_index(index)
        del self.items[index]
        self.save_data()

    def _check_index(self, index: int):
        # Python reads items[-1] as "the last item", so typing 0 would hit the wrong task.
        if not 0 <= index < len(self.items):
            raise IndexError(index)
    
    def reset_daily_items(self):
        """Reset all daily items that were completed yesterday or earlier"""
        today = datetime.datetime.now().date()
        for item in self.items:
            if item.daily and item.completed:
                # Reset if completed before today
                if item.completed_date and item.completed_date < today:
                    item.reset()
        self.save_data()
    
    def cleanup_old_items(self):
        """Remove non-daily completed items that are older than 7 days"""
        today = datetime.datetime.now().date()
        self.items = [item for item in self.items 
                     if not item.completed 
                     or item.daily 
                     or not item.completed_date  # check before the date math below
                     or (today - item.completed_date).days <= 7]
        self.save_data()
    
    def get_today_tasks(self) -> List[TodoItem]:
        """Get everything due by today, then the most urgent tasks, then daily ones"""
        # Reset daily items first
        self.reset_daily_items()
        
        # Due by today first, then by priority, then the soonest due date
        incomplete_items = [item for item in self.items if not item.completed]
        incomplete_items.sort(key=lambda x: (not x.is_due(), -x.priority.value,
                                             x.due_date or datetime.date.max))
        
        # Return up to 5 one-off items + all daily items
        today_tasks = []
        daily_items = [item for item in incomplete_items if item.daily]
        
        # Limit to 5 one-off items, unless more than 5 are due. Never hide a due task.
        one_off_items = [item for item in incomplete_items if not item.daily]
        due_count = sum(item.is_due() for item in one_off_items)
        today_tasks.extend(one_off_items[:max(5, due_count)])
        today_tasks.extend(daily_items)
        
        return today_tasks
    
    def get_all_tasks_by_priority(self) -> Dict[Priority, List[TodoItem]]:
        """Get all tasks organized by priority"""
        organized = {priority: [] for priority in Priority}
        for item in self.items:
            organized[item.priority].append(item)
        return organized
    
    def display_today_tasks(self):
        """Display today's tasks in a nice format"""
        today_tasks = self.get_today_tasks()
        
        print("\n" + "="*50)
        print("🎯 DO TODAY - HIGHEST PRIORITY TASKS")
        print("="*50)
        
        if not today_tasks:
            print("No tasks for today! Add some tasks or enjoy your free time! 🎉")
            return
        
        for item in today_tasks:
            # Show the same number that "Complete Task" and "Remove Task" ask for.
            i = self.items.index(item) + 1
            status = "✓" if item.completed else " "
            priority_icon = {
                Priority.LOW: "🟢",
                Priority.MEDIUM: "🟡", 
                Priority.HIGH: "🟠",
                Priority.URGENT: "🔴"
            }
            daily_icon = " 🔄" if item.daily else ""
            print(f"{i}. [{status}] {priority_icon[item.priority]} {item.title}{daily_icon}{item.due_label()}")
    
    def display_all_tasks(self):
        """Display all tasks organized by priority"""
        self.reset_daily_items()  # so yesterday's daily tasks do not still look done
        organized = self.get_all_tasks_by_priority()
        
        print("\n" + "="*50)
        print("📋 ALL TASKS (Organized by Priority)")
        print("="*50)
        
        for priority in reversed(Priority):
            items = organized[priority]
            if items:
                print(f"\n{priority.name} PRIORITY:")
                for item in items:
                    i = self.items.index(item) + 1
                    status = "✓" if item.completed else " "
                    daily_icon = " 🔄" if item.daily else ""
                    print(f"  {i}. [{status}] {item.title}{daily_icon}{item.due_label()}")
    
    def save_data(self):
        """Save todo data to file"""
        data = {
            'items': [item.to_dict() for item in self.items]
        }
        try:
            with open(self.filename, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def load_data(self):
        """Load todo data from file"""
        if os.path.exists(self.filename):
            try:
                with open(self.filename, 'r') as f:
                    data = json.load(f)
                    self.items = [TodoItem.from_dict(item_data) for item_data in data['items']]
            except Exception as e:
                # Keep the unreadable file. The next save would overwrite it for good.
                backup = self.filename + ".broken"
                os.replace(self.filename, backup)
                print(f"Error loading data: {e}. Your old file is safe in {backup}")
                self.items = []

def ask_due_date():
    """Keep asking until the date is valid or left blank (None)."""
    while True:
        text = input("Due date (YYYY-MM-DD, blank for none): ").strip()
        if not text:
            return None
        try:
            return datetime.date.fromisoformat(text)
        except ValueError:
            print("Please use a real date like 2026-12-24.")

def main():
    todo_list = SmartTodoList()
    
    while True:
        print("\n" + "="*50)
        print("🤖 SMART TODO LIST MANAGER")
        print("="*50)
        print("1. View Today's Tasks")
        print("2. View All Tasks")
        print("3. Add New Task")
        print("4. Complete Task")
        print("5. Remove Task")
        print("6. Auto-cleanup (remove old completed tasks)")
        print("7. Exit")
        
        choice = input("\nChoose an option (1-7): ").strip()
        
        if choice == '1':
            todo_list.display_today_tasks()
            
        elif choice == '2':
            todo_list.display_all_tasks()
            
        elif choice == '3':
            title = input("Enter task title: ").strip()
            if not title:
                print("A task needs a title!")
                continue
            print("\nPriority levels:")
            print("1. LOW 🟢")
            print("2. MEDIUM 🟡") 
            print("3. HIGH 🟠")
            print("4. URGENT 🔴")
            
            priority_choice = input("Choose priority (1-4): ").strip()
            priorities = {'1': Priority.LOW, '2': Priority.MEDIUM, '3': Priority.HIGH, '4': Priority.URGENT}
            
            daily_choice = input("Is this a daily task? (y/n): ").strip().lower()
            daily = daily_choice == 'y'
            # Daily tasks are due every day, so a date would mean nothing.
            due_date = None if daily else ask_due_date()
            
            if priority_choice in priorities:
                todo_list.add_item(title, priorities[priority_choice], daily, due_date)
                print("Task added successfully! ✅")
            else:
                print("Invalid priority choice!")
                
        elif choice == '4':
            todo_list.display_all_tasks()
            try:
                index = int(input("Enter task number to complete: ")) - 1
                todo_list.complete_item(index)
                print("Task completed! ✅")
            except (ValueError, IndexError):
                print("Invalid task number!")
                
        elif choice == '5':
            todo_list.display_all_tasks()
            try:
                index = int(input("Enter task number to remove: ")) - 1
                todo_list.remove_item(index)
                print("Task removed! 🗑️")
            except (ValueError, IndexError):
                print("Invalid task number!")
                
        elif choice == '6':
            todo_list.cleanup_old_items()
            print("Old completed tasks cleaned up! 🧹")
            
        elif choice == '7':
            print("Goodbye! 👋")
            break
            
        else:
            print("Invalid choice! Please try again.")

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        # Ctrl+C or Ctrl+D. Nothing is lost, every change was already saved.
        print("\nGoodbye! 👋")
