library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
package util_pkg is
  function crc32_byte(c : std_logic_vector(31 downto 0); d : std_logic_vector(7 downto 0)) return std_logic_vector;
  function hex(x : std_logic_vector(3 downto 0)) return std_logic_vector;
end package;
package body util_pkg is
  function crc32_byte(c : std_logic_vector(31 downto 0); d : std_logic_vector(7 downto 0)) return std_logic_vector is
    variable r : std_logic_vector(31 downto 0) := c; variable b : std_logic;
  begin
    for k in 0 to 7 loop
      b := r(0) xor d(k); r := '0' & r(31 downto 1);
      if b = '1' then r := r xor x"EDB88320"; end if;
    end loop;
    return r;
  end function;
  function hex(x : std_logic_vector(3 downto 0)) return std_logic_vector is
    variable u : unsigned(7 downto 0) := resize(unsigned(x), 8);
  begin
    if u < 10 then return std_logic_vector(u + 48); else return std_logic_vector(u + 55); end if;
  end function;
end package body;
