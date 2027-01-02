Процедура ShowContract(Кнопка)
    Сообщить(ContractNumber + " / " + Counterparty);
КонецПроцедуры

Процедура LoadTerms() Экспорт
    Terms = Новый ТаблицаЗначений;
    Terms.Колонки.Добавить("Name", Новый ОписаниеТипов("Строка"), "Term");
    Terms.Колонки.Добавить("Value", Новый ОписаниеТипов("Строка"), "Value");
    Row = Terms.Добавить();
    Row.Name = "Delivery";
    Row.Value = "Weekly";
    ЭлементыФормы.TermsTable.СоздатьКолонки();
КонецПроцедуры

ПодключитьОбработчикОжидания("LoadTerms", 0.5, Истина);
