library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all;
entity seg7 is
  port (clk : in std_logic; digits : in std_logic_vector(15 downto 0); dig_on : in std_logic_vector(3 downto 0);
        seg : out std_logic_vector(6 downto 0); an : out std_logic_vector(3 downto 0));     -- actifs a 0, seg(0) = a
end entity;
architecture rtl of seg7 is signal c : unsigned(17 downto 0) := (others => '0'); begin
  process (clk) variable i : natural range 0 to 3; begin if rising_edge(clk) then
    c <= c + 1; i := to_integer(c(17 downto 16)); an <= "1111"; an(i) <= not dig_on(i);
    case digits(4*i+3 downto 4*i) is
      when x"0" => seg <= "1000000"; when x"1" => seg <= "1111001"; when x"2" => seg <= "0100100"; when x"3" => seg <= "0110000"; when x"4" => seg <= "0011001";
      when x"5" => seg <= "0010010"; when x"6" => seg <= "0000010"; when x"7" => seg <= "1111000"; when x"8" => seg <= "0000000"; when x"9" => seg <= "0010000"; when others => seg <= "0111111";
    end case;
  end if; end process;
end architecture;
