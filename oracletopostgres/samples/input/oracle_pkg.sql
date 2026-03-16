CREATE OR REPLACE PACKAGE hr.pkg_emp AS
  FUNCTION get_emp_salary(p_empno IN NUMBER) RETURN NUMBER;
  PROCEDURE give_raise(p_empno IN NUMBER, p_pct IN NUMBER, p_new_salary OUT NUMBER);
END pkg_emp;
/

CREATE OR REPLACE PACKAGE BODY hr.pkg_emp AS

  FUNCTION get_emp_salary(p_empno IN NUMBER) RETURN NUMBER IS
    v_sal NUMBER;
  BEGIN
    SELECT sal INTO v_sal FROM emp WHERE empno = p_empno;
    RETURN NVL(v_sal, 0);
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      RETURN 0;
  END get_emp_salary;

  PROCEDURE give_raise(p_empno IN NUMBER, p_pct IN NUMBER, p_new_salary OUT NUMBER) IS
  BEGIN
    UPDATE emp SET sal = sal * (1 + p_pct/100) WHERE empno = p_empno;
    SELECT sal INTO p_new_salary FROM emp WHERE empno = p_empno;
  END give_raise;

END pkg_emp;
/