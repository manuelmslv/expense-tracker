
import argparse
import json
import csv
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# Constants
DATA_FILE = "expenses.json"
BUDGET_FILE = "budgets.json"


class ExpenseTracker:
    def __init__(self, data_file: str = DATA_FILE):
        self.data_file = Path(data_file)
        self.budget_file = Path(BUDGET_FILE)
        self.expenses = self._load_expenses()
        self.budgets = self._load_budgets()

    def _load_expenses(self) -> List[Dict]:
        """Load expenses from JSON file"""
        if not self.data_file.exists():
            return []
        
        try:
            with open(self.data_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading expenses: {e}", file=sys.stderr)
            return []

    def _load_budgets(self) -> Dict:
        """Load budgets from JSON file"""
        if not self.budget_file.exists():
            return {}
        
        try:
            with open(self.budget_file, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Error loading budgets: {e}", file=sys.stderr)
            return {}

    def _save_expenses(self) -> None:
        """Save expenses to JSON file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.expenses, f, indent=2)
        except IOError as e:
            print(f"Error saving expenses: {e}", file=sys.stderr)
            sys.exit(1)

    def _save_budgets(self) -> None:
        """Save budgets to JSON file"""
        try:
            with open(self.budget_file, 'w') as f:
                json.dump(self.budgets, f, indent=2)
        except IOError as e:
            print(f"Error saving budgets: {e}", file=sys.stderr)
            sys.exit(1)

    def _get_next_id(self) -> int:
        """Get the next available expense ID"""
        if not self.expenses:
            return 1
        return max(expense['id'] for expense in self.expenses) + 1

    def add_expense(self, description: str, amount: float, category: Optional[str] = None) -> None:
        """Add a new expense"""
        if amount <= 0:
            print("Error: Amount must be positive", file=sys.stderr)
            sys.exit(1)

        expense = {
            'id': self._get_next_id(),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'description': description,
            'amount': amount,
            'category': category or 'Uncategorized'
        }

        self.expenses.append(expense)
        self._save_expenses()
        print(f"Expense added successfully (ID: {expense['id']})")

        # Check budget warning
        self._check_budget_warning(expense['date'])

    def update_expense(self, expense_id: int, description: Optional[str] = None, 
                      amount: Optional[float] = None, category: Optional[str] = None) -> None:
        """Update an existing expense"""
        expense = self._find_expense(expense_id)
        
        if not expense:
            print(f"Error: Expense with ID {expense_id} not found", file=sys.stderr)
            sys.exit(1)

        if description:
            expense['description'] = description
        if amount is not None:
            if amount <= 0:
                print("Error: Amount must be positive", file=sys.stderr)
                sys.exit(1)
            expense['amount'] = amount
        if category:
            expense['category'] = category

        self._save_expenses()
        print(f"Expense updated successfully (ID: {expense_id})")

    def delete_expense(self, expense_id: int) -> None:
        """Delete an expense by ID"""
        expense = self._find_expense(expense_id)
        
        if not expense:
            print(f"Error: Expense with ID {expense_id} not found", file=sys.stderr)
            sys.exit(1)

        self.expenses.remove(expense)
        self._save_expenses()
        print("Expense deleted successfully")

    def _find_expense(self, expense_id: int) -> Optional[Dict]:
        """Find an expense by ID"""
        return next((exp for exp in self.expenses if exp['id'] == expense_id), None)

    def list_expenses(self, category: Optional[str] = None) -> None:
        """List all expenses or filter by category"""
        expenses = self.expenses
        
        if category:
            expenses = [exp for exp in expenses if exp['category'].lower() == category.lower()]
            if not expenses:
                print(f"No expenses found for category: {category}")
                return

        if not expenses:
            print("No expenses recorded")
            return

        # Print header
        print(f"{'ID':<5} {'Date':<12} {'Description':<20} {'Amount':<10} {'Category':<15}")
        print("-" * 65)

        # Print expenses
        for expense in expenses:
            print(f"{expense['id']:<5} {expense['date']:<12} {expense['description']:<20} "
                  f"${expense['amount']:<9.2f} {expense['category']:<15}")

    def summary(self, month: Optional[int] = None) -> None:
        """Show summary of expenses, optionally filtered by month"""
        expenses = self.expenses
        
        if month:
            current_year = datetime.now().year
            expenses = [
                exp for exp in expenses 
                if datetime.strptime(exp['date'], '%Y-%m-%d').month == month
                and datetime.strptime(exp['date'], '%Y-%m-%d').year == current_year
            ]

        total = sum(exp['amount'] for exp in expenses)

        if month:
            month_name = datetime(2000, month, 1).strftime('%B')
            print(f"Total expenses for {month_name}: ${total:.2f}")
        else:
            print(f"Total expenses: ${total:.2f}")

        # Show category breakdown if there are expenses
        if expenses and not month:
            print("\nBreakdown by category:")
            categories = {}
            for exp in expenses:
                cat = exp['category']
                categories[cat] = categories.get(cat, 0) + exp['amount']
            
            for cat, amount in sorted(categories.items(), key=lambda x: x[1], reverse=True):
                print(f"  {cat}: ${amount:.2f}")

    def set_budget(self, month: int, amount: float) -> None:
        """Set budget for a specific month"""
        if amount <= 0:
            print("Error: Budget must be positive", file=sys.stderr)
            sys.exit(1)

        if month < 1 or month > 12:
            print("Error: Month must be between 1 and 12", file=sys.stderr)
            sys.exit(1)

        current_year = datetime.now().year
        key = f"{current_year}-{month:02d}"
        self.budgets[key] = amount
        self._save_budgets()
        
        month_name = datetime(2000, month, 1).strftime('%B')
        print(f"Budget set for {month_name} {current_year}: ${amount:.2f}")

    def _check_budget_warning(self, expense_date: str) -> None:
        """Check if current month's expenses exceed budget"""
        date_obj = datetime.strptime(expense_date, '%Y-%m-%d')
        key = f"{date_obj.year}-{date_obj.month:02d}"
        
        if key not in self.budgets:
            return

        month_expenses = [
            exp for exp in self.expenses
            if exp['date'].startswith(key)
        ]
        total = sum(exp['amount'] for exp in month_expenses)
        budget = self.budgets[key]

        if total > budget:
            month_name = date_obj.strftime('%B')
            print(f"\n⚠️  WARNING: You have exceeded your budget for {month_name}!")
            print(f"Budget: ${budget:.2f} | Spent: ${total:.2f} | Over by: ${total - budget:.2f}")

    def export_to_csv(self, filename: str = "expenses.csv") -> None:
        """Export expenses to CSV file"""
        if not self.expenses:
            print("No expenses to export")
            return

        try:
            with open(filename, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['id', 'date', 'description', 'amount', 'category'])
                writer.writeheader()
                writer.writerows(self.expenses)
            print(f"Expenses exported successfully to {filename}")
        except IOError as e:
            print(f"Error exporting to CSV: {e}", file=sys.stderr)
            sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Expense Tracker - Manage your personal finances',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Add expense
    add_parser = subparsers.add_parser('add', help='Add a new expense')
    add_parser.add_argument('--description', required=True, help='Expense description')
    add_parser.add_argument('--amount', type=float, required=True, help='Expense amount')
    add_parser.add_argument('--category', help='Expense category')

    # Update expense
    update_parser = subparsers.add_parser('update', help='Update an existing expense')
    update_parser.add_argument('--id', type=int, required=True, help='Expense ID')
    update_parser.add_argument('--description', help='New description')
    update_parser.add_argument('--amount', type=float, help='New amount')
    update_parser.add_argument('--category', help='New category')

    # Delete expense
    delete_parser = subparsers.add_parser('delete', help='Delete an expense')
    delete_parser.add_argument('--id', type=int, required=True, help='Expense ID to delete')

    # List expenses
    list_parser = subparsers.add_parser('list', help='List all expenses')
    list_parser.add_argument('--category', help='Filter by category')

    # Summary
    summary_parser = subparsers.add_parser('summary', help='Show expenses summary')
    summary_parser.add_argument('--month', type=int, help='Month number (1-12)')

    # Set budget
    budget_parser = subparsers.add_parser('set-budget', help='Set budget for a month')
    budget_parser.add_argument('--month', type=int, required=True, help='Month number (1-12)')
    budget_parser.add_argument('--amount', type=float, required=True, help='Budget amount')

    # Export to CSV
    export_parser = subparsers.add_parser('export', help='Export expenses to CSV')
    export_parser.add_argument('--output', default='expenses.csv', help='Output filename')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    tracker = ExpenseTracker()

    try:
        if args.command == 'add':
            tracker.add_expense(args.description, args.amount, args.category)
        elif args.command == 'update':
            tracker.update_expense(args.id, args.description, args.amount, args.category)
        elif args.command == 'delete':
            tracker.delete_expense(args.id)
        elif args.command == 'list':
            tracker.list_expenses(args.category)
        elif args.command == 'summary':
            tracker.summary(args.month)
        elif args.command == 'set-budget':
            tracker.set_budget(args.month, args.amount)
        elif args.command == 'export':
            tracker.export_to_csv(args.output)
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(0)


if __name__ == '__main__':
    main()