"""An expression stack for interactive postfix entry and reuse."""
from .wavecalc import parse


class ExpressionStack:
    def __init__(self):
        self.stack=[]
        self.history=[]

    def remember(self,expression):
        if expression in self.history:self.history.remove(expression)
        self.history.insert(0,expression)
        del self.history[100:]

    def push(self,expression):
        parse(expression)
        if len(self.stack)>=100:raise ValueError('The stack contains 100 expressions.')
        self.stack.append(expression)
        self.remember(expression)

    def apply(self,action):
        if not self.stack:raise ValueError('Push an expression first.')
        if action=='Drop':self.stack.pop();return
        if action=='Duplicate':self.push(self.stack[-1]);return
        if len(self.stack)<2:raise ValueError('Push two operands first.')
        if action=='Swap':
            self.stack[-2:]=self.stack[-2:][::-1];return
        if action not in ('+','-','*','/','**'):raise ValueError('Choose an arithmetic operator.')
        expression='('+self.stack[-2]+') '+action+' ('+self.stack[-1]+')'
        parse(expression)
        self.stack[-2:]=[expression]
        self.remember(expression)
